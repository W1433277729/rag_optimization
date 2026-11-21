import sys
import uuid
from typing import List

from pymilvus import DataType

from common.config.milvus_config import milvus_config
from common.logging.logger import logger, node_log, step_log
from processor.import_processor.state import ImportGraphState
from utils.cache.semantic_cache import semantic_cache
from utils.clients.milvus_utils import get_milvus_client
from utils.clients.mongo_parent_store import cleanup_old_parent_docs, update_active_doc_version
from utils.escape_milvus_string_utils import escape_milvus_string
from utils.task_utils import add_running_task, add_done_task

# 租户 / ACL 兜底基线：与 milvus_expr_builder、state 默认值保持一致
DEFAULT_TENANT = "default"
PUBLIC_ROLE = "public"
# 多租户 / ACL / 版本治理必备字段：存量集合缺失任一字段即视为旧版 Schema，必须显式拦截
GOVERNANCE_SCHEMA_FIELDS = ("parent_id", "tenant_id", "access_roles", "doc_version", "is_active")

# VARCHAR 字段长度上限（与 Schema 定义保持一致，超长会整批写入失败，因此写入前防御式截断）
FIELD_MAX_LENGTHS = {
    "content": 65535,
    "title": 512,
    "parent_title": 512,
    "file_title": 512,
    "item_name": 512,
    "parent_id": 1024,
}
ARRAY_MAX_CAPACITY = 16
ARRAY_ELEMENT_MAX_LENGTH = 128


def _safe_tenant(tenant_id) -> str:
    """归一化租户标识：None/空串回落 default，严禁出现空租户写入"""
    tenant = str(tenant_id).strip() if tenant_id is not None else ""
    return tenant or DEFAULT_TENANT


def _normalize_access_roles(access_roles) -> List[str]:
    """归一化角色白名单：去空去重排序并强制包含 public，与在线 ACL 过滤语义对齐"""
    if access_roles is None:
        raw: List[str] = []
    elif isinstance(access_roles, str):
        raw = access_roles.split(",")
    else:
        try:
            raw = [str(r) for r in access_roles]
        except TypeError:
            raw = []

    cleaned = {str(r).strip() for r in raw if str(r).strip()}
    cleaned.add(PUBLIC_ROLE)
    # ARRAY 字段容量上限保护：超容量同样会导致整批写入失败
    return sorted(cleaned)[:ARRAY_MAX_CAPACITY]


def _truncate_text(value, max_length: int) -> str:
    """VARCHAR 防御式截断（按字符数），仅超长时截断，避免单条超长字段整批写失败"""
    text = "" if value is None else str(value)
    if len(text) <= max_length:
        return text
    logger.warning(f"字段长度 {len(text)} 超过 Schema 上限 {max_length}，已截断写入（请检查上游切分）")
    return text[:max_length]


def _extract_field_names(describe_result) -> set:
    """
    兼容不同 pymilvus 版本 describe_collection 的返回结构，提取字段名集合

    兼容两种形态：
    1. dict：{"fields": [{"name": "..."}]} 或 {"schema": {"fields": [...]}}；
    2. 对象：obj.fields，元素为 FieldSchema（.name / .field_name）。
    """
    fields = None
    if isinstance(describe_result, dict):
        fields = describe_result.get("fields")
        if fields is None and isinstance(describe_result.get("schema"), dict):
            fields = describe_result["schema"].get("fields")
    else:
        fields = getattr(describe_result, "fields", None)

    names = set()
    for field in fields or []:
        if isinstance(field, dict):
            name = field.get("name") or field.get("field_name")
        else:
            name = getattr(field, "name", None) or getattr(field, "field_name", None)
        if name:
            names.add(str(name))
    return names


def _assert_governance_schema(milvus_client, collection_name: str, env_var_name: str, v2_collection_hint: str) -> None:
    """
    存量集合兼容性防护（写库前强制校验）

    旧版集合缺少 tenant_id / access_roles / is_active / doc_version / parent_id 时，
    新数据写入会出现「字段缺失 + 过滤条件失效」的静默错乱（跨租户串数据、无法热切换、
    无法回捞父块），比直接报错危险得多。因此这里显式抛出可操作异常，要求运维迁移集合。

    :raises RuntimeError: Schema 不兼容或无法读取 Schema 时抛出（含完整处置指引）
    """
    try:
        describe_result = milvus_client.describe_collection(collection_name=collection_name)
        field_names = _extract_field_names(describe_result)
    except Exception as e:
        raise RuntimeError(
            f"无法读取 Milvus 集合 [{collection_name}] 的 Schema（{e}）。"
            f"在无法确认多租户治理字段的情况下继续写入可能造成跨租户数据错乱，已中止入库。\n"
            f"处置建议：1) 检查 MILVUS_URL / Milvus 服务状态后重试；"
            f"2) 若该集合为存量旧版集合，请在 .env 中将 {env_var_name} 切换为 V2 集合名"
            f"（如 {env_var_name}={v2_collection_hint}）后重新入库。"
        ) from e

    if not field_names:
        raise RuntimeError(
            f"Milvus 集合 [{collection_name}] 的 Schema 字段信息为空，无法校验多租户治理字段，已中止入库。\n"
            f"处置建议：确认集合状态；或在 .env 中将 {env_var_name} 切换为 V2 集合名"
            f"（如 {env_var_name}={v2_collection_hint}）后重新入库。"
        )

    missing = [name for name in GOVERNANCE_SCHEMA_FIELDS if name not in field_names]
    if missing:
        raise RuntimeError(
            f"Milvus 集合 [{collection_name}] 为存量旧版 Schema，缺少治理字段：{missing}。\n"
            f"该集合无法承载「租户隔离 / ACL / 版本无空窗热切换 / 父块回捞」，"
            f"继续写入会导致条件过滤失效与跨租户数据错乱，已中止入库。\n"
            f"处置建议（二选一后重试）：\n"
            f"  1) 升级集合名：在 .env 中设置 {env_var_name}={v2_collection_hint}，由程序自动按新 Schema 建集合；\n"
            f"  2) 迁移/重建集合：先备份旧数据，再按新版 Schema"
            f"（parent_id/tenant_id/access_roles/doc_version/is_active）重建并回灌。"
        )


@step_log("step_1_validate_and_get_data")
def step_1_validate_and_get_data(state):
    # 从状态中获取embeddings_content
    embeddings_content = state.get("embeddings_content")
    if not embeddings_content:
        logger.error(f"embeddings_content没有值,业务无法继续,提前终止!")
        raise ValueError(f"embeddings_content没有值,业务无法继续,提前终止!")
    return embeddings_content


@step_log("step_2_prepared_chunks_collection")
def step_2_prepared_chunks_collection():
    # 获取milvus客户端
    milvus_client = get_milvus_client()
    if milvus_client is None:
        logger.error("Milvus 客户端不可用，无法准备切片集合（请检查 MILVUS_URL 配置与 Milvus 服务状态）")
        raise RuntimeError("Milvus 客户端不可用，切片集合无法创建/校验，已中止入库（请检查 MILVUS_URL 与 Milvus 服务状态）")

    collection_name = milvus_config.chunks_collection
    # 判断集合是否存在
    has_collection = milvus_client.has_collection(collection_name=collection_name)
    if has_collection:
        # 存量旧集合兼容性防护：缺 tenant_id / is_active 等治理字段时直接给出可操作迁移提示
        _assert_governance_schema(milvus_client, collection_name, "CHUNKS_COLLECTION", "kb_chunks_v2")
        logger.info(f"{collection_name}已经存在且包含多租户治理字段,可以直接使用!")
        return
    logger.info(f"{collection_name}不存在,进行集合的创建!")

    # 创建schema
    schema = milvus_client.create_schema(
        auto_id=True,
        enable_dynamic_field=True,
    )
    # 向shcema中添加字段
    schema.add_field(field_name="chunk_id",datatype=DataType.INT64,is_primary=True)
    schema.add_field(field_name="content",datatype=DataType.VARCHAR,max_length=65535)
    schema.add_field(field_name="title",datatype=DataType.VARCHAR,max_length=512)
    schema.add_field(field_name="parent_title",datatype=DataType.VARCHAR,max_length=512)
    schema.add_field(field_name="file_title",datatype=DataType.VARCHAR,max_length=512)
    schema.add_field(field_name="item_name",datatype=DataType.VARCHAR,max_length=512)
    schema.add_field(field_name="part",datatype=DataType.INT8)
    # --- 企业级多租户 / ACL / 版本治理字段（V2.1 新增）---
    schema.add_field(field_name="parent_id",datatype=DataType.VARCHAR,max_length=1024)
    schema.add_field(field_name="tenant_id",datatype=DataType.VARCHAR,max_length=128)
    schema.add_field(
        field_name="access_roles",
        datatype=DataType.ARRAY,
        element_type=DataType.VARCHAR,
        max_capacity=ARRAY_MAX_CAPACITY,
        max_length=ARRAY_ELEMENT_MAX_LENGTH,
    )
    schema.add_field(field_name="doc_version",datatype=DataType.VARCHAR,max_length=64)
    schema.add_field(field_name="is_active",datatype=DataType.BOOL)
    schema.add_field(field_name="dense_vector",datatype=DataType.FLOAT_VECTOR,dim=1024)
    schema.add_field(field_name="sparse_vector",datatype=DataType.SPARSE_FLOAT_VECTOR)

    # 创建索引参数
    index_params = milvus_client.prepare_index_params()
    # 添加稠密索引
    index_params.add_index(
        field_name="dense_vector",  # Name of the vector field to be indexed
        index_type="HNSW",  # Type of the index to create
        index_name="dense_vector_index",  # Name of the index to create
        metric_type="COSINE",  # Metric type used to measure similarity
        params={
            "M": 64,  # Maximum number of neighbors each node can connect to in the graph
            "efConstruction": 100  # Number of candidate neighbors considered for connection during index construction
        }  # Index building params
    )
    # 添加稀疏索引
    index_params.add_index(
        field_name="sparse_vector",  # Name of the sparse vector field to index
        index_type="SPARSE_INVERTED_INDEX",  # Type of the index to create
        index_name="sparse_vector_index",  # Name of the index to create
        metric_type="IP",  # Metric type used for full text search
        params={"inverted_index_algo": "DAAT_MAXSCORE"},
    )
    # 创建集合
    milvus_client.create_collection(
        collection_name=collection_name,
        schema=schema,
        index_params=index_params
    )
    logger.info(f"在milvus上创建{collection_name}集合成功")


@step_log("step_3_insert_new_version")
def step_3_insert_new_version(embeddings_content, tenant_id: str, access_roles: List[str],
                              doc_version: str) -> tuple[list, bool]:
    """
    写入新版本向量（只插入，不删除任何历史数据）

    :return: (实际写入的记录列表, flush 是否确认成功)
    """
    milvus_client = get_milvus_client()
    if milvus_client is None:
        logger.error("Milvus 客户端不可用，切片向量无法入库")
        raise RuntimeError("Milvus 客户端不可用，切片向量无法入库（请检查 MILVUS_URL 配置与 Milvus 服务状态）")
    collection_name = milvus_config.chunks_collection

    records: list = []
    for chunk in embeddings_content:
        if not isinstance(chunk, dict):
            logger.warning(f"跳过非法切片（非字典类型）：{type(chunk)}")
            continue
        if chunk.get("dense_vector") is None or chunk.get("sparse_vector") is None:
            logger.error(f"切片缺少向量，已跳过：title={chunk.get('title')}, parent_id={chunk.get('parent_id')}")
            continue

        record = dict(chunk)
        # 治理字段：全部由状态/参数统一裁决，杜绝切片自带的脏值造成跨租户写入
        record["parent_id"] = _truncate_text(record.get("parent_id"), FIELD_MAX_LENGTHS["parent_id"])
        record["tenant_id"] = tenant_id
        record["access_roles"] = list(access_roles)
        record["doc_version"] = doc_version
        record["is_active"] = True
        # VARCHAR 长度防御：单条超长会导致整批 insert 失败
        for field_name, max_length in FIELD_MAX_LENGTHS.items():
            if field_name in record:
                record[field_name] = _truncate_text(record.get(field_name), max_length)
        records.append(record)

    if not records:
        logger.error("没有任何合法切片可写入 Milvus，已中止入库")
        raise RuntimeError("没有任何合法切片可写入 Milvus（全部缺少向量或类型非法），已中止入库")

    milvus_client.insert(collection_name=collection_name, data=records)
    logger.info(
        f"新版本向量写入完成：collection={collection_name}, tenant={tenant_id}, "
        f"version={doc_version}, 条数={len(records)}"
    )

    # flush 确认新版本进入可检索状态；未确认前绝不清理旧版本
    flushed = True
    try:
        milvus_client.flush(collection_name=collection_name)
    except Exception as e:
        flushed = False
        logger.error(
            f"新版本向量 flush 未确认成功，本轮跳过旧版本清理以避免检索空窗：{e}",
            exc_info=True,
        )
    return records, flushed


@step_log("step_4_cleanup_old_versions")
def step_4_cleanup_old_versions(tenant_id: str, file_title: str, doc_version: str) -> bool:
    """
    清理旧版本向量（无空窗热切换的最后一步）

    过滤条件严格限定为：同租户 + 同文件名 + 版本号不等于当前新版本。
    所有用户可控值统一走 escape_milvus_string 转义并双引号包裹，杜绝表达式注入。
    """
    if not file_title or not doc_version:
        logger.warning("file_title / doc_version 为空，跳过旧版本向量清理（避免误删全部数据）")
        return False

    milvus_client = get_milvus_client()
    if milvus_client is None:
        logger.error("Milvus 客户端不可用，旧版本向量清理跳过（新版本已生效，不影响检索正确性）")
        return False

    expr = (
        f'tenant_id == "{escape_milvus_string(tenant_id)}" '
        f'and file_title == "{escape_milvus_string(file_title)}" '
        f'and doc_version != "{escape_milvus_string(doc_version)}"'
    )
    try:
        milvus_client.delete(collection_name=milvus_config.chunks_collection, filter=expr)
        logger.info(
            f"旧版本向量清理完成：tenant={tenant_id}, file={file_title}, 保留版本={doc_version}"
        )
        return True
    except Exception as e:
        # 清理失败仅保留冗余旧数据，不过期数据仍可被 is_active/tenant 条件正常过滤，绝不阻断主链路
        logger.error(f"旧版本向量清理失败（新版本已生效，旧数据冗余保留）：{e}", exc_info=True)
        return False


@step_log("step_5_cleanup_old_parent_docs")
def step_5_cleanup_old_parent_docs(tenant_id: str, file_title: str, doc_version: str) -> None:
    """清理 MongoDB 旧版本父块（与向量清理同版本口径，避免 Small-to-Big 回捞到过期父章节）"""
    try:
        deleted = cleanup_old_parent_docs(tenant_id, file_title, doc_version)
        logger.info(f"旧版本父文档块清理结果：tenant={tenant_id}, file={file_title}, 删除={deleted}")
    except Exception as e:
        logger.error(f"旧版本父文档块清理异常（已降级继续）：{e}", exc_info=True)


@step_log("step_6_update_doc_registry")
def step_6_update_doc_registry(tenant_id: str, file_title: str, doc_hash: str, doc_version: str) -> None:
    """更新文档版本注册表：供下次入口前置去重与版本回溯使用"""
    try:
        update_active_doc_version(tenant_id, file_title, doc_hash, doc_version)
    except Exception as e:
        logger.error(f"文档版本注册更新异常（已降级继续，下次仍会重新入库）：{e}", exc_info=True)


@step_log("step_7_invalidate_semantic_cache")
def step_7_invalidate_semantic_cache(tenant_id: str) -> None:
    """
    立即失效该租户的语义缓存（热切换闭环的最后一环）

    文档内容已更新但缓存仍是旧答案 = 脏读；因此必须在入库完成后主动清空该租户全部命名空间。
    semantic_cache 内部已降级为进程内 LRU，这里再包一层异常隔离，绝不阻断入库主链路。
    """
    try:
        removed = semantic_cache.invalidate_tenant(tenant_id)
        logger.info(f"语义缓存失效完成：tenant={tenant_id}, 清除条目={removed}")
    except Exception as e:
        logger.error(f"语义缓存失效异常（已降级，缓存将按 TTL 自然过期）：{e}", exc_info=True)


@node_log("node_import_milvus")
def node_import_milvus(state: ImportGraphState) -> ImportGraphState:
    """
    节点: 导入向量库 (node_import_milvus)
    """
    # TODO 1. 准备日志和任务列表
    add_running_task(state['task_id'], "node_import_milvus")
    # TODO 2.获取并校验参数
    embeddings_content = step_1_validate_and_get_data(state)

    # 租户 / ACL / 版本：全链路兜底（兼容单节点调试 / 历史任务）
    tenant_id = _safe_tenant(state.get("tenant_id"))
    access_roles = _normalize_access_roles(state.get("access_roles"))
    doc_version = (
        str(state.get("doc_version") or "").strip()
        or str((embeddings_content[0] or {}).get("doc_version") or "").strip()
        or uuid.uuid4().hex[:12]
    )
    file_title = (
        str(state.get("file_title") or "").strip()
        or str((embeddings_content[0] or {}).get("file_title") or "").strip()
    )
    doc_hash = str(state.get("doc_hash") or "").strip()

    # TODO 3. 准备存储切片集合（新建新 Schema / 存量旧集合 Schema 校验）
    step_2_prepared_chunks_collection()

    # TODO 4. 无空窗热切换 1/4：先写入新版本（is_active=True, doc_version=new）
    _, flushed = step_3_insert_new_version(embeddings_content, tenant_id, access_roles, doc_version)

    # TODO 5~6. 无空窗热切换 2/4、3/4：flush 确认后再清理旧向量 / 旧父块 / 更新版本注册表
    if flushed:
        step_4_cleanup_old_versions(tenant_id, file_title, doc_version)
        step_5_cleanup_old_parent_docs(tenant_id, file_title, doc_version)
        step_6_update_doc_registry(tenant_id, file_title, doc_hash, doc_version)
    else:
        # flush 未确认时新版本可能尚不可检索：此时删旧向量/旧父块会造成空窗，
        # 更新注册表会让下次同文件上传被误判「未变化」而跳过，因此三者一律跳过。
        logger.error(
            "新版本向量 flush 未确认成功，本轮跳过「清理旧向量 / 清理旧父块 / 更新版本注册表」："
            "旧版本数据继续可检索，避免出现「旧版本已删、新版本未就绪」的检索空窗，"
            "同时保证下次上传同一文件仍会完整重跑入库"
        )

    # TODO 7. 无空窗热切换 4/4：立即失效该租户旧语义缓存，杜绝「新文档 + 旧答案」脏读
    # 说明：无论 flush 是否确认，新版本都可能稍后可见，缓存失效必须无条件执行（失败已内部降级）
    step_7_invalidate_semantic_cache(tenant_id)

    logger.info(
        f"{file_title}文档对应的数据已经完成向量数据库的导入,导入的数量:{len(embeddings_content)},"
        f"tenant={tenant_id}, version={doc_version}!"
    )

    state["tenant_id"] = tenant_id
    state["access_roles"] = access_roles
    state["doc_version"] = doc_version
    if file_title:
        state["file_title"] = file_title
    # TODO 8.添加到已完成列表
    add_done_task(state['task_id'], 'node_import_milvus')
    return state

if __name__ == '__main__':
    # --- 单元测试 ---
    # 目的：验证 Milvus 导入节点的完整流程，包括连接、创建集合、清理旧版本数据和插入新版本数据。

    # 构造测试数据
    dim = 1024
    test_state = {
        "task_id": "test_milvus_task",
        "item_name":"测试项目_Milvus",
        "file_title": "test.pdf",
        "tenant_id": "default",
        "access_roles": ["public"],
        "doc_hash": "test_hash_value",
        "doc_version": "testver000001",
        "embeddings_content": [
            {
                "content": "Milvus 测试文本 1",
                "title": "测试标题",
                "item_name": "测试项目_Milvus",  # 必须有 item_name，用于幂等清理
                "parent_title":"test.pdf",
                "parent_id": "default_test.pdf_testver000001_p1",
                "part":1,
                "file_title": "test.pdf",
                "tenant_id": "default",
                "access_roles": ["public"],
                "doc_version": "testver000001",
                "dense_vector": [0.1] * dim,  # 模拟 Dense Vector
                "sparse_vector": {1: 0.5, 10: 0.8}  # 模拟 Sparse Vector
            }
,
            {
                "content": "Milvus 测试文本 2",
                "title": "测试标题2",
                "item_name": "测试项目_Milvus",  # 必须有 item_name，用于幂等清理
                "parent_title": "test.pdf2",
                "parent_id": "default_test.pdf_testver000001_p2",
                "part": 1,
                "file_title": "test.pdf",
                "tenant_id": "default",
                "access_roles": ["public"],
                "doc_version": "testver000001",
                "dense_vector": [0.2] * dim,  # 模拟 Dense Vector
                "sparse_vector": {1: 0.5, 10: 0.8}  # 模拟 Sparse Vector
            }
        ]
    }

    print("正在执行 Milvus 导入节点测试...")
    try:
        # 执行节点函数
        result_state = node_import_milvus(test_state)
    except Exception as e:
        print(f"❌ 测试失败: {e}")
