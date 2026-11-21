"""
在线知识图谱路由查询节点（node_query_kg）

职责：
1. 仅在 state["route_mode"] == "deep_kg" 时执行图谱混合检索（稠密 + 稀疏）；
2. 强制通过 build_milvus_filter 注入 tenant_id + is_active + ACL 过滤；
3. 返回 limit=8 条 type="kg" 的文档供后续 RRF / Rerank 汇聚；
4. 其余车道（fast / standard / cache_hit）零检索开销直接返回 {"kg_docs": []}；
5. 任何异常 / 空召回 / 集合缺失均安全降级为空列表，绝不抛 ValueError 中断主问答链路。
"""

from common.config.milvus_config import milvus_config
from common.logging.logger import logger, node_log, step_log
from processor.query_processor.state import QueryGraphState
from utils.clients.milvus_expr_builder import build_milvus_filter
from utils.clients.milvus_utils import (
    create_hybrid_search_requests,
    get_milvus_client,
    hybrid_search,
)
from utils.lm.embedding_utils import generate_embeddings
from utils.task_utils import add_done_task, add_running_task

# 图谱通道召回条数（按任务卡要求固定为 8）
KG_SEARCH_LIMIT = 8
# 稠密 / 稀疏向量融合权重
KG_DENSE_WEIGHT = 0.5
KG_SPARSE_WEIGHT = 0.5
# 图谱检索输出字段
KG_OUTPUT_FIELDS = [
    "head",
    "relation",
    "tail",
    "evidence",
    "content",
    "item_name",
    "file_title",
    "doc_version",
]
# 在线查询必须具备的企业级字段，缺失时安全跳过，避免查询旧集合报错
KG_REQUIRED_FIELDS = {
    "tenant_id",
    "access_roles",
    "is_active",
    "dense_vector",
    "sparse_vector",
}


@step_log("step_1_check_route_mode")
def step_1_check_route_mode(state) -> bool:
    """路由闸门：仅 deep_kg 车道启用图谱检索。"""
    return (state or {}).get("route_mode") == "deep_kg"


@step_log("step_2_build_query_vectors")
def step_2_build_query_vectors(state):
    """为问题生成 BGE-M3 稠密 + 稀疏双路向量；失败返回 None 由节点降级。"""
    query = str(state.get("rewritten_query") or state.get("original_query") or "").strip()
    if not query:
        logger.warning("图谱查询：问题文本为空，跳过图谱检索")
        return None

    try:
        embedding_result = generate_embeddings([query])
        dense_list = embedding_result.get("dense") or []
        sparse_list = embedding_result.get("sparse") or []
        if not dense_list or not sparse_list:
            logger.warning("图谱查询：问题向量为空，跳过图谱检索")
            return None
        return dense_list[0], sparse_list[0]
    except Exception as e:
        logger.error(f"图谱查询：问题向量生成失败，已降级跳过：{e}")
        return None


@step_log("step_3_build_acl_filter")
def step_3_build_acl_filter(state) -> str:
    """
    统一构建图谱检索过滤表达式：
    强制 tenant_id + is_active + ACL（access_roles 始终含 public）；
    item_names 非空时额外收敛到对应商品，为空时绝不抛异常。
    """
    item_names = state.get("item_names")
    # 兼容字符串与列表；空值交由 build_milvus_filter 自动忽略
    if isinstance(item_names, str):
        item_names = [x.strip() for x in item_names.split(",") if x.strip()]
    return build_milvus_filter(
        tenant_id=state.get("tenant_id"),
        user_roles=state.get("user_roles"),
        item_names=item_names or None,
        only_active=True,
    )


def _collection_has_required_fields(milvus_client, collection_name: str) -> bool:
    """校验存量图谱集合是否包含租户/ACL/双路向量字段，避免查询期报错。"""
    try:
        desc = milvus_client.describe_collection(collection_name=collection_name)
        fields = {f.get("name") for f in (desc or {}).get("fields", []) if isinstance(f, dict)}
    except Exception as e:
        logger.warning(f"图谱查询：读取集合 {collection_name} Schema 失败，已跳过：{e}")
        return False

    missing = KG_REQUIRED_FIELDS - fields
    if missing:
        logger.warning(
            f"图谱集合 {collection_name} 缺少字段 {sorted(missing)}，"
            f"已跳过图谱检索。请迁移集合或配置 ENTITY_NAME_COLLECTION=kb_graph_entity_names_v2。"
        )
        return False
    return True


@step_log("step_4_hybrid_search_kg")
def step_4_hybrid_search_kg(dense_vector, sparse_vector, expr: str):
    """执行带 ACL 过滤的图谱稠密 + 稀疏混合检索；任何失败返回空列表。"""
    collection_name = getattr(milvus_config, "entity_name_collection", None)
    if not collection_name:
        logger.warning("图谱查询：未配置 ENTITY_NAME_COLLECTION，跳过图谱检索")
        return []

    milvus_client = get_milvus_client()
    if milvus_client is None:
        logger.warning("图谱查询：Milvus 客户端不可用，已降级跳过")
        return []

    try:
        if not milvus_client.has_collection(collection_name=collection_name):
            logger.info(f"图谱查询：集合 {collection_name} 不存在，跳过图谱检索")
            return []
    except Exception as e:
        logger.warning(f"图谱查询：集合存在性检查失败，已跳过：{e}")
        return []

    if not _collection_has_required_fields(milvus_client, collection_name):
        return []

    try:
        reqs_list = create_hybrid_search_requests(
            dense_vector=dense_vector,
            sparse_vector=sparse_vector,
            expr=expr,
            limit=KG_SEARCH_LIMIT,
        )
        response = hybrid_search(
            client=milvus_client,
            collection_name=collection_name,
            reqs=reqs_list,
            ranker_weights=(KG_DENSE_WEIGHT, KG_SPARSE_WEIGHT),
            norm_score=True,
            limit=KG_SEARCH_LIMIT,
            output_fields=KG_OUTPUT_FIELDS,
        )
    except Exception as e:
        logger.error(f"图谱查询：混合检索执行失败，已降级返回空结果：{e}", exc_info=True)
        return []

    if not response:
        return []
    return response[0] or []


@step_log("step_5_format_kg_docs")
def step_5_format_kg_docs(real_response) -> list:
    """把 Milvus 原始结果转换为统一文档结构，并标记 type="kg"。"""
    kg_docs = []
    for item in real_response or []:
        if not isinstance(item, dict):
            continue
        entity = item.get("entity") or {}
        if not isinstance(entity, dict):
            continue
        doc = dict(entity)
        doc["score"] = item.get("distance")
        doc["type"] = "kg"
        # 兼容下游 Rerank 节点对 content / text / title 的读取习惯
        if not doc.get("content"):
            doc["content"] = (
                f"【主体】{doc.get('head', '')}\n"
                f"【关系】{doc.get('relation', '')}\n"
                f"【客体】{doc.get('tail', '')}"
            )
        doc["text"] = doc.get("content")
        doc["title"] = (
            f"{doc.get('head', '')} {doc.get('relation', '')} {doc.get('tail', '')}"
        ).strip()
        kg_docs.append(doc)

    return kg_docs[:KG_SEARCH_LIMIT]


@node_log("node_query_kg")
def node_query_kg(state: QueryGraphState):
    """
    节点：在线知识图谱路由查询（node_query_kg）
    仅 deep_kg 车道执行；其余车道直接返回空列表，零检索开销。
    """
    # 零开销车道：非 deep_kg 不生成向量、不连接 Milvus
    if not step_1_check_route_mode(state):
        logger.debug("图谱查询：当前路由非 deep_kg，跳过图谱通道")
        return {"kg_docs": []}

    kg_docs = []
    try:
        add_running_task(
            state.get("session_id"),
            "node_query_kg",
            state.get("is_stream", False),
        )
    except Exception as e:
        logger.warning(f"图谱查询：任务状态登记失败（不影响主流程）：{e}")

    try:
        vectors = step_2_build_query_vectors(state)
        if vectors is None:
            return {"kg_docs": []}
        dense_vector, sparse_vector = vectors

        expr = step_3_build_acl_filter(state)
        real_response = step_4_hybrid_search_kg(dense_vector, sparse_vector, expr)
        kg_docs = step_5_format_kg_docs(real_response)
        logger.info(f"图谱查询完成：召回 {len(kg_docs)} 条 type=kg 文档")
    except Exception as e:
        # 图谱属增强通道，任何异常均降级为空结果，绝不中断主问答链路
        logger.error(f"图谱查询节点异常，已降级返回空结果：{e}", exc_info=True)
        kg_docs = []
    finally:
        try:
            add_done_task(
                state.get("session_id"),
                "node_query_kg",
                state.get("is_stream", False),
            )
        except Exception as e:
            logger.warning(f"图谱查询：任务完成状态登记失败（不影响主流程）：{e}")

    return {"kg_docs": kg_docs}


if __name__ == "__main__":
    # 本地轻量自测：非 deep_kg 车道应零开销返回空列表（不连接 Milvus / 不加载模型）
    mock_state = {
        "session_id": "test_kg_session",
        "is_stream": False,
        "route_mode": "standard",
        "tenant_id": "default",
        "user_roles": ["public"],
        "rewritten_query": "HAK 180 烫金机故障如何排查",
    }
    print(node_query_kg(mock_state))
