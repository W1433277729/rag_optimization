"""
线上可观测模块（Langfuse 全链路追踪 + RAG 结构化指标打点）

企业级设计红线：
1. import 期零网络 I/O、零异常：未安装 langfuse / 未配置密钥时，get_langfuse_callback 返回 None；
2. 任何观测动作（回调构建、指标打点、耗时统计）失败都只记录日志，绝不向主问答链路抛异常；
3. 不硬依赖 loguru：缺少 common.logging.logger 时降级为标准库 logging（离线评测/独立脚本可直接 import）；
4. 额外提供会话级耗时打点（mark_query_start / consume_query_start），用于在不污染
   QueryGraphState schema 的前提下，统计「意图路由 → 答案输出」的端到端延迟。

用法：
    from utils.observability.tracing import (
        get_langfuse_callback,
        record_rag_metrics,
        mark_query_start,
        consume_query_start,
    )

    handler = get_langfuse_callback(session_id, tenant_id, user_roles)  # 未配置时为 None
    llm = get_llm_client(callbacks=[handler] if handler else None)
    record_rag_metrics(session_id, route_mode, latency_ms, top_score, retry_count, cache_hit)
"""

import json
import os
import threading
import time
from collections import OrderedDict
from typing import Dict, List, Optional

# 项目统一日志：离线环境缺少 loguru 时降级为标准库 logging，保证本模块始终可导入
try:
    from common.logging.logger import logger
except Exception:  # pragma: no cover - 仅兜底离线/评测环境
    import logging

    logger = logging.getLogger(__name__)

# -------------------------- Langfuse 环境变量 --------------------------
LANGFUSE_PUBLIC_KEY_ENV = "LANGFUSE_PUBLIC_KEY"
LANGFUSE_SECRET_KEY_ENV = "LANGFUSE_SECRET_KEY"
LANGFUSE_HOST_ENV = "LANGFUSE_HOST"
LANGFUSE_ALT_HOST_ENV = "LANGFUSE_BASE_URL"

# 进程级缓存：避免每次请求都重复尝试 import / 重复打印同一条降级日志
_handler_class = None
_handler_class_resolved = False
_handler_warned = False
_handler_lock = threading.Lock()

# -------------------------- 会话耗时打点 --------------------------
# key: session_id -> 查询开始时间戳（time.time()）
_QUERY_START_LOCK = threading.Lock()
_QUERY_START: "OrderedDict[str, float]" = OrderedDict()
_QUERY_START_MAX_SIZE = 2000
_QUERY_START_TTL_SECONDS = 3600


def _safe_str(value) -> str:
    """任意值安全转字符串（None -> 空串）"""
    if value is None:
        return ""
    try:
        return str(value).strip()
    except Exception:
        return ""


def _normalize_roles(user_roles) -> List[str]:
    """归一化角色列表：兼容 None / 逗号分隔字符串 / 可迭代对象，去空去重并保持顺序"""
    if user_roles is None:
        return []
    if isinstance(user_roles, str):
        raw = user_roles.split(",")
    else:
        try:
            raw = list(user_roles)
        except TypeError:
            return []
    roles: List[str] = []
    for role in raw:
        cleaned = _safe_str(role)
        if cleaned and cleaned not in roles:
            roles.append(cleaned)
    return roles


def _resolve_handler_class():
    """
    延迟解析 Langfuse CallbackHandler 类（兼容 v2 / v3 两种包路径）

    - langfuse >= 3.x: `from langfuse.langchain import CallbackHandler`
    - langfuse 2.x   : `from langfuse.callback import CallbackHandler`
    未安装时返回 None，且只告警一次。
    """
    global _handler_class, _handler_class_resolved, _handler_warned

    if _handler_class_resolved:
        return _handler_class
    with _handler_lock:
        if _handler_class_resolved:
            return _handler_class

        candidates = (
            ("langfuse.langchain", "CallbackHandler"),
            ("langfuse.callback", "CallbackHandler"),
        )
        for module_name, attr_name in candidates:
            try:
                module = __import__(module_name, fromlist=[attr_name])
                handler_cls = getattr(module, attr_name)
                _handler_class = handler_cls
                logger.info(f"Langfuse 可观测已就绪：{module_name}.{attr_name}")
                break
            except Exception:
                continue

        if _handler_class is None and not _handler_warned:
            logger.warning("未安装 langfuse 或包结构不兼容，Langfuse 追踪已禁用（不影响主链路）")
            _handler_warned = True

        _handler_class_resolved = True
        return _handler_class


def _build_handler_kwargs(session_id: str, tenant_id: str, user_roles: List[str]) -> Dict:
    """
    构造 CallbackHandler 参数

    同时准备「带会话上下文」与「最小参数」两套 kwargs：不同 Langfuse 版本对
    session_id / trace_name / metadata 的支持不一致，构造失败时回退最小参数。
    """
    public_key = _safe_str(os.getenv(LANGFUSE_PUBLIC_KEY_ENV))
    secret_key = _safe_str(os.getenv(LANGFUSE_SECRET_KEY_ENV))
    host = _safe_str(os.getenv(LANGFUSE_HOST_ENV) or os.getenv(LANGFUSE_ALT_HOST_ENV))

    base: Dict = {"public_key": public_key, "secret_key": secret_key}
    if host:
        base["host"] = host

    contextual = dict(base)
    if session_id:
        contextual["session_id"] = session_id
        contextual["trace_name"] = f"rag-query-{session_id}"
    contextual["metadata"] = {
        "tenant_id": tenant_id or "default",
        "user_roles": ",".join(user_roles) if user_roles else "public",
    }
    if tenant_id:
        contextual["tags"] = [f"tenant:{tenant_id}"]
    return {"contextual": contextual, "minimal": base}


def get_langfuse_callback(session_id, tenant_id, user_roles):
    """
    构建 Langfuse LangChain 回调（全链路 trace）

    :param session_id:  会话标识（Langfuse session 维度）
    :param tenant_id:   租户标识（写入 trace metadata，便于按部门审计）
    :param user_roles:  当前用户角色（写入 trace metadata）
    :return: CallbackHandler 实例；未配置密钥 / 未安装依赖 / 构造失败均返回 None
    """
    try:
        public_key = _safe_str(os.getenv(LANGFUSE_PUBLIC_KEY_ENV))
        secret_key = _safe_str(os.getenv(LANGFUSE_SECRET_KEY_ENV))
        if not public_key or not secret_key:
            # 未配置可观测后端属于正常部署形态，静默返回 None
            logger.debug("未配置 LANGFUSE_PUBLIC_KEY / LANGFUSE_SECRET_KEY，跳过 Langfuse 追踪")
            return None

        handler_cls = _resolve_handler_class()
        if handler_cls is None:
            return None

        kwargs_group = _build_handler_kwargs(
            session_id=_safe_str(session_id),
            tenant_id=_safe_str(tenant_id),
            user_roles=_normalize_roles(user_roles),
        )

        last_error = None
        # 三级回退：带上下文参数 → 仅密钥参数 → 无参数（部分 Langfuse 版本直接从环境变量读取配置）
        for kwargs in (kwargs_group["contextual"], kwargs_group["minimal"], {}):
            try:
                return handler_cls(**kwargs)
            except Exception as e:  # 版本差异导致的入参不支持：降级到更保守的参数
                last_error = e
        logger.warning(f"Langfuse CallbackHandler 构造失败，追踪已禁用（不影响主链路）：{last_error}")
        return None
    except Exception as e:
        # 观测能力属于旁路，任何异常都不得影响主问答链路
        logger.warning(f"Langfuse 回调初始化异常，追踪已禁用（不影响主链路）：{e}")
        return None


def _to_float(value, default: float = 0.0) -> float:
    """安全数值转换：None / 非数值回到默认值"""
    try:
        if value is None:
            return default
        result = float(value)
        # NaN / inf 统一收敛为默认值，避免指标序列化失败
        if result != result or result in (float("inf"), float("-inf")):
            return default
        return result
    except (TypeError, ValueError):
        return default


def _to_int(value, default: int = 0) -> int:
    """安全整数转换"""
    try:
        if value is None:
            return default
        return int(value)
    except (TypeError, ValueError):
        return default


def record_rag_metrics(session_id, route_mode, latency_ms, top_score, retry_count, cache_hit) -> Dict:
    """
    RAG 结构化指标打点（单行 JSON，便于日志采集侧直接解析）

    记录字段：session_id / route_mode / latency_ms / top_score / retry_count / cache_hit / ts。
    设计为纯本地、零外部依赖：日志采集失败或未接 Langfuse 都不影响主链路。

    :return: 实际打点的结构化字典（便于单元测试断言）
    """
    payload: Dict = {
        "event": "rag_metrics",
        "session_id": _safe_str(session_id),
        "route_mode": _safe_str(route_mode) or "standard",
        "latency_ms": round(max(_to_float(latency_ms), 0.0), 2),
        "top_score": round(_to_float(top_score), 4),
        "retry_count": max(_to_int(retry_count), 0),
        "cache_hit": bool(cache_hit),
        "ts": int(time.time() * 1000),
    }
    try:
        logger.info(f"[RAG_METRICS] {json.dumps(payload, ensure_ascii=False, sort_keys=True)}")
    except Exception as e:  # 采集侧异常不得影响业务
        logger.warning(f"RAG 指标打点失败（已忽略）：{e}")
    return payload


def mark_query_start(session_id, start_ts: Optional[float] = None) -> None:
    """
    记录一次查询的开始时间（供答案节点计算端到端延迟）

    使用进程内有序字典而非扩展 QueryGraphState：避免状态 schema 膨胀，
    并在超过容量 / TTL 时自动淘汰，杜绝长进程内存泄漏。
    """
    sid = _safe_str(session_id)
    if not sid:
        return
    try:
        now = time.time()
        with _QUERY_START_LOCK:
            _QUERY_START[sid] = _to_float(start_ts, now) or now
            _QUERY_START.move_to_end(sid)
            # 容量控制
            while len(_QUERY_START) > _QUERY_START_MAX_SIZE:
                _QUERY_START.popitem(last=False)
            # 惰性 TTL 清理（只清理队首，成本可控）
            while _QUERY_START:
                oldest_sid, oldest_ts = next(iter(_QUERY_START.items()))
                if now - oldest_ts <= _QUERY_START_TTL_SECONDS:
                    break
                _QUERY_START.pop(oldest_sid, None)
    except Exception as e:  # 打点失败不得影响业务
        logger.debug(f"查询起始时间打点失败（已忽略）：{e}")


def consume_query_start(session_id) -> Optional[float]:
    """
    取出并移除查询开始时间（一次性消费，避免同一 session 的旧时间被重复使用）

    :return: 开始时间戳；不存在 / 已过期返回 None
    """
    sid = _safe_str(session_id)
    if not sid:
        return None
    try:
        with _QUERY_START_LOCK:
            start_ts = _QUERY_START.pop(sid, None)
        if start_ts is None:
            return None
        if time.time() - start_ts > _QUERY_START_TTL_SECONDS:
            return None
        return start_ts
    except Exception as e:
        logger.debug(f"查询起始时间读取失败（已忽略）：{e}")
        return None


__all__ = [
    "get_langfuse_callback",
    "record_rag_metrics",
    "mark_query_start",
    "consume_query_start",
]
