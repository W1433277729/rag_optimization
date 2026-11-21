"""
MongoDB 父文档仓库 + 文档版本注册库（Small-to-Big 召回底座）

职责：
1. kb_parent_docs   —— 存储按 H1–H6 章节 / 完整 Markdown 表格切出的父级文档块，
   供在线检索在命中子块后回捞完整上下文（Small-to-Big）；
2. kb_doc_registry —— 存储「租户 + 文件」维度的当前生效版本号与原始文件 hash，
   支撑入口前置去重（文件未变直接跳过昂贵解析）与无空窗版本热切换。

企业级容错约束：
- pymongo 采用懒加载，模块导入阶段零网络连接、零异常；
- MongoDB 未安装 / 未启动 / 连接超时 / 执行异常时，一律记录日志并安全降级返回
  （查询类返回空值、写入类静默跳过），绝不向上抛异常中断主问答或入库主链路；
- 连接失败后进入冷却期，避免每次调用都阻塞在 TCP 超时上。
"""

import os
import threading
import time
from typing import Dict, List, Optional

# 项目统一日志：离线评测/独立脚本环境缺少第三方依赖时降级为标准库 logging，保证模块可导入
try:
    from common.logging.logger import logger
except Exception:  # pragma: no cover - 仅兜底离线环境
    import logging

    logger = logging.getLogger(__name__)

# 集合名：父文档块 / 文档版本注册表
PARENT_COLLECTION = "kb_parent_docs"
REGISTRY_COLLECTION = "kb_doc_registry"

# 连接与重试参数：短超时 + 冷却期，保证外部存储不可用时快速失败而非拖垮主链路
_CONNECT_TIMEOUT_MS = 2000
_SOCKET_TIMEOUT_MS = 3000
_RETRY_COOLDOWN_SECONDS = 60.0
_BATCH_SIZE = 500

# 连接状态（模块级单例，懒加载）
_state = {
    "client": None,       # MongoClient 实例
    "db": None,           # 数据库对象
    "next_retry_ts": 0.0,  # 冷却截止时间戳
    "indexes_ready": False,  # 索引是否已创建
}
_lock = threading.Lock()


def _safe_tenant(tenant_id) -> str:
    """归一化租户ID：None/空串统一回落到 default，避免跨租户串数据"""
    if tenant_id is None:
        return "default"
    tenant = str(tenant_id).strip()
    return tenant or "default"


def _safe_text(value) -> str:
    """归一化字符串字段：None -> ""，并去除首尾空白"""
    return str(value).strip() if value is not None else ""


def _enter_cooldown() -> None:
    """标记连接不可用并进入冷却期，让后续调用快速返回"""
    _state["next_retry_ts"] = time.time() + _RETRY_COOLDOWN_SECONDS


def _reset_connection() -> None:
    """关闭并清空连接，等待冷却期后重连（异常时调用，绝不抛出）"""
    client = _state.get("client")
    _state["db"] = None
    _state["client"] = None
    _state["indexes_ready"] = False
    _enter_cooldown()
    if client is not None:
        try:
            client.close()
        except Exception:
            pass


def _connect_locked() -> Optional[object]:
    """在锁内完成一次连接尝试与 ping 探活，失败返回 None 并进入冷却期"""
    mongo_url = _safe_text(os.getenv("MONGO_URL"))
    db_name = _safe_text(os.getenv("MONGO_DB_NAME"))

    if not mongo_url or not db_name:
        logger.error("MongoDB 父文档库不可用：MONGO_URL / MONGO_DB_NAME 未配置，已安全降级")
        _enter_cooldown()
        return None

    try:
        # 懒加载：仅在真正需要持久化时才引入驱动，保证模块可导入性
        from pymongo import MongoClient
    except Exception as e:
        logger.warning(f"MongoDB 驱动不可用（pymongo 未安装）：{e}，父文档存储已安全降级")
        _enter_cooldown()
        return None

    client = None
    try:
        client = MongoClient(
            mongo_url,
            serverSelectionTimeoutMS=_CONNECT_TIMEOUT_MS,
            connectTimeoutMS=_CONNECT_TIMEOUT_MS,
            socketTimeoutMS=_SOCKET_TIMEOUT_MS,
        )
        # 显式探活：MongoClient 构造本身不建立连接，ping 才能真实感知服务不可用
        client.admin.command("ping")
        db = client[db_name]
        _state["client"] = client
        _state["db"] = db
        _state["next_retry_ts"] = 0.0
        logger.info(f"MongoDB 父文档库连接成功：db={db_name}")
        return db
    except Exception as e:
        logger.warning(f"MongoDB 父文档库连接失败，已安全降级（{_RETRY_COOLDOWN_SECONDS:.0f}s 后重试）：{e}")
        if client is not None:
            try:
                client.close()
            except Exception:
                pass
        _enter_cooldown()
        return None


def _get_db() -> Optional[object]:
    """
    获取数据库连接（懒加载单例）
    :return: 可用 db 对象；未配置/驱动缺失/服务不可用时返回 None，调用方需安全降级
    """
    if _state["db"] is not None:
        return _state["db"]
    if time.time() < _state["next_retry_ts"]:
        return None
    with _lock:
        if _state["db"] is not None:
            return _state["db"]
        if time.time() < _state["next_retry_ts"]:
            return None
        return _connect_locked()


def _ensure_indexes(db) -> None:
    """首次拿到连接后创建索引（幂等），失败仅告警不影响主流程"""
    if _state["indexes_ready"]:
        return
    try:
        # parent_id 唯一：同一父块重复写入走 upsert，保证幂等
        db[PARENT_COLLECTION].create_index([("parent_id", 1)], unique=True)
        # 版本清理与按文档回捞的核心查询路径
        db[PARENT_COLLECTION].create_index([("tenant_id", 1), ("file_title", 1), ("doc_version", 1)])
        # 版本注册表：租户 + 文件 唯一确定一条生效记录
        db[REGISTRY_COLLECTION].create_index([("tenant_id", 1), ("file_title", 1)], unique=True)
        _state["indexes_ready"] = True
    except Exception as e:
        logger.warning(f"MongoDB 父文档库索引创建失败（不影响读写，仅性能下降）：{e}")


def _handle_error(action: str, exc: Exception) -> None:
    """统一的异常兜底：记录日志 + 标记连接失效，绝不向外抛出"""
    logger.error(f"MongoDB 父文档库操作失败[{action}]，已安全降级：{exc}")
    _reset_connection()


# ======================== 对外标准函数（供 Wave 1 并行调用） ========================

def check_doc_hash_unchanged(tenant_id, file_title, doc_hash) -> bool:
    """
    校验「租户 + 文件」的原始文件 hash 是否与当前生效版本一致（入口前置去重）

    :param tenant_id: 租户标识
    :param file_title: 文档标题（去重维度）
    :param doc_hash: 本次原始文件字节的 SHA-256
    :return: True=未变化可跳过入库；False=需要入库（含任何异常/配置缺失的保守结果）
    """
    tenant = _safe_tenant(tenant_id)
    title = _safe_text(file_title)
    digest = _safe_text(doc_hash)

    # 缺少必要维度时无法判断，保守返回 False（必须重新入库，避免误跳过）
    if not title or not digest:
        return False

    try:
        db = _get_db()
        if db is None:
            return False
        _ensure_indexes(db)
        doc = db[REGISTRY_COLLECTION].find_one(
            {"tenant_id": tenant, "file_title": title, "doc_hash": digest},
            {"_id": 1},
        )
        return doc is not None
    except Exception as e:
        _handle_error("check_doc_hash_unchanged", e)
        return False


def save_parent_docs(parent_docs: List[Dict]) -> None:
    """
    批量持久化父文档块（按 parent_id upsert，天然幂等，可重复调用）

    :param parent_docs: 父块字典列表，至少需包含 parent_id；
                        建议同时携带 tenant_id / file_title / doc_version / parent_title / text
    """
    if not parent_docs:
        return

    normalized: List[Dict] = []
    for item in parent_docs:
        if not isinstance(item, dict):
            continue
        parent_id = _safe_text(item.get("parent_id"))
        if not parent_id:
            logger.warning("跳过缺少 parent_id 的父文档块，避免产生无法回捞的孤儿数据")
            continue
        doc = dict(item)
        doc["parent_id"] = parent_id
        doc["tenant_id"] = _safe_tenant(item.get("tenant_id"))
        doc["file_title"] = _safe_text(item.get("file_title"))
        doc["doc_version"] = _safe_text(item.get("doc_version"))
        doc["updated_at"] = time.time()
        normalized.append(doc)

    if not normalized:
        return

    try:
        db = _get_db()
        if db is None:
            logger.warning(f"MongoDB 不可用，{len(normalized)} 个父文档块未持久化（已降级，不影响向量入库）")
            return
        _ensure_indexes(db)

        from pymongo import UpdateOne

        written = 0
        for i in range(0, len(normalized), _BATCH_SIZE):
            batch = normalized[i: i + _BATCH_SIZE]
            ops = [UpdateOne({"parent_id": d["parent_id"]}, {"$set": d}, upsert=True) for d in batch]
            result = db[PARENT_COLLECTION].bulk_write(ops, ordered=False)
            written += (result.upserted_count or 0) + (result.modified_count or 0)
        logger.info(f"父文档块写入完成：提交 {len(normalized)} 条，新增/更新 {written} 条")
    except Exception as e:
        _handle_error("save_parent_docs", e)


def fetch_parent_docs_by_ids(parent_ids: List[str]) -> Dict[str, Dict]:
    """
    按 parent_id 批量回捞父文档块（Small-to-Big 召回）

    :param parent_ids: 父块ID列表
    :return: {parent_id: 父块字典}；查询失败或无命中返回 {}，调用方保留子块原文即可
    """
    if not parent_ids:
        return {}

    # 去空去重，保持确定性
    ids: List[str] = []
    seen = set()
    for pid in parent_ids:
        s = _safe_text(pid)
        if s and s not in seen:
            seen.add(s)
            ids.append(s)
    if not ids:
        return {}

    try:
        db = _get_db()
        if db is None:
            return {}
        _ensure_indexes(db)

        result: Dict[str, Dict] = {}
        for i in range(0, len(ids), _BATCH_SIZE):
            batch = ids[i: i + _BATCH_SIZE]
            for doc in db[PARENT_COLLECTION].find({"parent_id": {"$in": batch}}):
                pid = _safe_text(doc.get("parent_id"))
                if not pid:
                    continue
                # 统一提供 text 字段，兼容上游用 content 命名的父块
                if doc.get("text") is None:
                    doc["text"] = doc.get("content") or ""
                result[pid] = doc
        return result
    except Exception as e:
        _handle_error("fetch_parent_docs_by_ids", e)
        return {}


def cleanup_old_parent_docs(tenant_id, file_title, active_version) -> int:
    """
    清理旧版本的孤儿父块（新版本已写入并 flush 后调用，实现无空窗热切换）

    :param tenant_id: 租户标识
    :param file_title: 文档标题
    :param active_version: 当前生效版本号，保留该版本，其余全部删除
    :return: 实际删除条数；参数缺失或异常时返回 0
    """
    tenant = _safe_tenant(tenant_id)
    title = _safe_text(file_title)
    version = _safe_text(active_version)

    # 缺少版本号时绝不删除，防止误删全部父块
    if not title or not version:
        logger.warning("cleanup_old_parent_docs 参数不完整（file_title/active_version 为空），已跳过清理")
        return 0

    try:
        db = _get_db()
        if db is None:
            return 0
        _ensure_indexes(db)
        result = db[PARENT_COLLECTION].delete_many(
            {"tenant_id": tenant, "file_title": title, "doc_version": {"$ne": version}}
        )
        deleted = result.deleted_count or 0
        logger.info(f"旧版本父文档块清理完成：tenant={tenant}, file={title}, 保留版本={version}, 删除={deleted}")
        return deleted
    except Exception as e:
        _handle_error("cleanup_old_parent_docs", e)
        return 0


def update_active_doc_version(tenant_id, file_title, doc_hash, new_version) -> None:
    """
    更新「租户 + 文件」的生效版本与原始 hash 注册表（供下次入口去重与版本回溯）

    :param tenant_id: 租户标识
    :param file_title: 文档标题
    :param doc_hash: 本次原始文件 SHA-256
    :param new_version: 本次生效版本号
    """
    tenant = _safe_tenant(tenant_id)
    title = _safe_text(file_title)
    digest = _safe_text(doc_hash)
    version = _safe_text(new_version)

    if not title or not version:
        logger.warning("update_active_doc_version 参数不完整（file_title/new_version 为空），已跳过注册")
        return

    try:
        db = _get_db()
        if db is None:
            logger.warning("MongoDB 不可用，文档版本注册跳过（已降级，下次仍会重新入库）")
            return
        _ensure_indexes(db)
        db[REGISTRY_COLLECTION].update_one(
            {"tenant_id": tenant, "file_title": title},
            {
                "$set": {
                    "tenant_id": tenant,
                    "file_title": title,
                    "doc_hash": digest,
                    "active_version": version,
                    "updated_at": time.time(),
                }
            },
            upsert=True,
        )
        logger.info(f"文档版本注册完成：tenant={tenant}, file={title}, version={version}")
    except Exception as e:
        _handle_error("update_active_doc_version", e)
