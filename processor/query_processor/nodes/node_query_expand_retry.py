"""
Agentic 反思重检节点（node_query_expand_retry）

触发条件（由 node_rerank 后的条件边调用 should_retry 判定）：
    最高精排分 < RETRY_SCORE_THRESHOLD（0.40）且 retry_count < MAX_RETRY_COUNT（1）

重检动作：
1. 扩展改写 rewritten_query（合并重写问题 + 商品名 + 原始问题，提升召回覆盖面）；
2. retry_count += 1，防止无限重检；
3. 清空 item_names（放宽检索过滤），但**严禁清空 tenant_id / user_roles**（Zero-Trust 底线）；
4. route_mode 升级为 "standard"（重检必须启用 HyDE / 联网等增强通道）；
5. 显式清理上一轮脏检索状态：embedding_chunks / hyde_embedding_chunks / rrf_chunks /
   reranked_docs 全部重置为空，并同步清理 web_search_docs / kg_docs / query_dense_vector，
   杜绝首轮残留数据混入第二轮融合与精排。

节点只返回「增量字典」，未出现在返回值中的状态字段（answer/history 等）保持原样。
"""

import sys

from common.logging.logger import logger, node_log, step_log
from processor.query_processor.state import QueryGraphState
from utils.task_utils import add_done_task, add_running_task

# 精排最高分低于该阈值视为召回质量不足 → 触发一次反思重检
RETRY_SCORE_THRESHOLD = 0.40
# 最多重检次数（1 表示只允许一轮重检，硬熔断杜绝死循环）
MAX_RETRY_COUNT = 1
# 扩展后的问题最大长度（字符），避免超长问题拖慢向量化与精排
QUERY_EXPAND_MAX_CHARS = 200

# 默认租户与公共角色：与 milvus_expr_builder / semantic_cache 的兜底基线保持一致
DEFAULT_TENANT = "default"
PUBLIC_ROLE = "public"


def _to_float(value, default: float = 0.0) -> float:
    """安全数值转换，避免脏数据导致比较运算抛异常"""
    try:
        if value is None:
            return default
        result = float(value)
        if result != result:  # NaN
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


def _safe_tenant(tenant_id) -> str:
    """归一化租户：空值回落 default，重检时绝不放开租户隔离"""
    if tenant_id is None:
        return DEFAULT_TENANT
    tenant = str(tenant_id).strip()
    return tenant or DEFAULT_TENANT


def _normalize_roles(user_roles) -> list:
    """归一化角色列表：去空去重、强制包含 public，重检时绝不放开 ACL"""
    if user_roles is None:
        raw = []
    elif isinstance(user_roles, str):
        raw = user_roles.split(",")
    else:
        try:
            raw = list(user_roles)
        except TypeError:
            raw = []
    roles: list = []
    for role in raw:
        cleaned = str(role).strip() if role is not None else ""
        if cleaned and cleaned not in roles:
            roles.append(cleaned)
    if PUBLIC_ROLE not in roles:
        roles.append(PUBLIC_ROLE)
    return roles


def _normalize_item_names(item_names) -> list:
    """item_names 归一化：兼容 None / 逗号分隔字符串 / 列表"""
    if not item_names:
        return []
    if isinstance(item_names, str):
        raw = item_names.split(",")
    else:
        try:
            raw = list(item_names)
        except TypeError:
            return []
    names: list = []
    for name in raw:
        cleaned = str(name).strip() if name is not None else ""
        if cleaned and cleaned not in names:
            names.append(cleaned)
    return names


def top_rerank_score(reranked_docs) -> float:
    """
    取精排结果最高分（rerank 已降序，但父块回捞/去重后仍取最大值，避免顺序假设）

    无召回文档返回 0.0：空召回同样满足「低于阈值」，允许一次扩展重检。
    """
    if not reranked_docs:
        return 0.0
    scores = []
    for doc in reranked_docs:
        if isinstance(doc, dict):
            scores.append(_to_float(doc.get("score")))
    return max(scores) if scores else 0.0


def should_retry(state) -> bool:
    """
    重检判定（图条件边与节点内部共用，保证唯一事实来源）

    条件：无既有答案、非缓存命中、retry_count < 1、最高精排分 < 0.40
    """
    if not state:
        return False
    if str(state.get("answer") or "").strip():
        return False
    if state.get("route_mode") == "cache_hit":
        return False
    if _to_int(state.get("retry_count"), 0) >= MAX_RETRY_COUNT:
        return False
    return top_rerank_score(state.get("reranked_docs")) < RETRY_SCORE_THRESHOLD


def build_expanded_query(rewritten_query, original_query, item_names) -> str:
    """
    扩展改写问题（确定性、零外部调用，避免重检阶段再引入 LLM 单点故障）

    组合顺序：重写问题 → 商品名 → 原始问题（去重、限长）。
    商品名写入问题文本的原因：重检会清空 item_names 过滤条件，把实体词留在文本里
    可以避免放宽过滤后语义漂移。
    """
    base = str(rewritten_query or "").strip()
    if not base:
        base = str(original_query or "").strip()

    parts: list = []
    if base:
        parts.append(base)

    names = _normalize_item_names(item_names)
    if names:
        names_text = " ".join(names)
        if names_text not in base:
            parts.append(names_text)

    original = str(original_query or "").strip()
    if original and original not in base:
        parts.append(original)

    expanded = " ".join(parts).strip()
    if len(expanded) > QUERY_EXPAND_MAX_CHARS:
        expanded = expanded[:QUERY_EXPAND_MAX_CHARS].strip()
    return expanded or base


@step_log("step_1_check_need_retry")
def step_1_check_need_retry(state):
    """
    二次校验是否需要重检（条件边已判定，此处防御直接调用/并发写状态）

    :return: (need_retry, top_score, retry_count)
    """
    need_retry = should_retry(state)
    top_score = top_rerank_score(state.get("reranked_docs"))
    retry_count = _to_int(state.get("retry_count"), 0)
    logger.info(
        f"反思重检判定：need_retry={need_retry}, top_score={top_score:.4f}, "
        f"retry_count={retry_count}, threshold={RETRY_SCORE_THRESHOLD}"
    )
    return need_retry, top_score, retry_count


@step_log("step_2_build_expanded_query")
def step_2_build_expanded_query(state) -> str:
    """扩展改写问题（合并重写问题 / 商品名 / 原始问题）"""
    expanded_query = build_expanded_query(
        state.get("rewritten_query"),
        state.get("original_query"),
        state.get("item_names"),
    )
    logger.info(f"反思重检：问题已扩展改写 -> {expanded_query}")
    return expanded_query


@step_log("step_3_reset_retrieval_state")
def step_3_reset_retrieval_state(state, expanded_query: str, retry_count: int) -> dict:
    """
    构造重检增量字典：清理首轮脏检索状态 + 保留租户/角色隔离

    说明：web_search_docs / kg_docs / query_dense_vector 也必须清理——
    - kg_docs：首轮 deep_kg 召回在第二轮（standard）不会再被 kg 节点覆盖时将成为脏数据；
    - web_search_docs：避免联网通道降级为空时仍残留首轮结果；
    - query_dense_vector：问题已被扩展改写，旧向量不可再用于缓存回写。
    """
    delta = {
        # --- 新问题与重检计数 ---
        "rewritten_query": expanded_query,
        "retry_count": retry_count + 1,
        # 放宽实体过滤（实体词已并入 expanded_query）
        "item_names": [],
        # 重检必须启用增强通道（HyDE / Web），同时保持 standard 语义
        "route_mode": "standard",
        # --- 显式清理首轮脏检索状态 ---
        "embedding_chunks": [],
        "hyde_embedding_chunks": [],
        "rrf_chunks": [],
        "reranked_docs": [],
        "web_search_docs": [],
        "kg_docs": [],
        "query_dense_vector": [],
        # --- 安全底线：租户与角色原样保留（严禁清空/放宽） ---
        "tenant_id": _safe_tenant(state.get("tenant_id")),
        "user_roles": _normalize_roles(state.get("user_roles")),
    }
    logger.info(
        f"反思重检：已清理首轮检索状态（retry_count={retry_count + 1}），"
        f"保留 tenant_id={delta['tenant_id']}, user_roles={delta['user_roles']}"
    )
    return delta


@node_log("node_query_expand_retry")
def node_query_expand_retry(state: QueryGraphState):
    """
    节点：Agentic 反思重检（问题扩展 + 脏状态清理 + 重检计数）
    仅返回增量字典；无条件重置检索通道，由后续扇出重新召回。
    """
    session_id = state.get("session_id")
    add_running_task(session_id, "node_query_expand_retry", state.get("is_stream", False))

    try:
        need_retry, _, retry_count = step_1_check_need_retry(state)
        if not need_retry:
            # 条件边已判断过；这里兜底防止 state 被并发修改导致无效重检
            logger.info("反思重检：当前状态不满足重检条件，本轮不重检")
            return {}

        expanded_query = step_2_build_expanded_query(state)
        return step_3_reset_retrieval_state(state, expanded_query, retry_count)
    except Exception as e:
        # 重检属增强能力，异常时绝不中断主链路；但必须自增 retry_count，
        # 否则图会再次判定「低分 + 未重检」→ 形成无限重检循环（硬熔断优先于功能完整性）
        logger.error(f"反思重检节点异常，已强制熔断本轮重检并继续输出：{e}", exc_info=True)
        fallback_retry_count = _to_int(state.get("retry_count"), 0) + 1
        return {
            "retry_count": fallback_retry_count,
            "route_mode": "standard",
            "item_names": [],
            "tenant_id": _safe_tenant(state.get("tenant_id")),
            "user_roles": _normalize_roles(state.get("user_roles")),
            "rewritten_query": str(state.get("rewritten_query") or state.get("original_query") or "").strip(),
            # 即使降级也必须清干净首轮状态，避免脏数据混入第二轮精排
            "embedding_chunks": [],
            "hyde_embedding_chunks": [],
            "rrf_chunks": [],
            "reranked_docs": [],
            "web_search_docs": [],
            "kg_docs": [],
            "query_dense_vector": [],
        }
    finally:
        add_done_task(session_id, "node_query_expand_retry", state.get("is_stream", False))


if __name__ == "__main__":
    # 本地轻量自测：验证空召回触发重检、脏状态清理与租户/角色保留
    mock_state = {
        "session_id": "test_retry_session",
        "is_stream": False,
        "route_mode": "deep_kg",
        "retry_count": 0,
        "rewritten_query": "HAK 180 烫金机报错",
        "original_query": "烫金机报错了怎么办",
        "item_names": ["HAK 180 烫金机"],
        "tenant_id": "dept_a",
        "user_roles": ["rd", "public"],
        "embedding_chunks": [{"chunk_id": "old_1"}],
        "hyde_embedding_chunks": [{"chunk_id": "old_2"}],
        "rrf_chunks": [{"chunk_id": "old_3"}],
        "reranked_docs": [{"chunk_id": "old_4", "score": 0.12}],
        "web_search_docs": [{"title": "old_web"}],
        "kg_docs": [{"title": "old_kg"}],
    }
    print("should_retry:", should_retry(mock_state))
    print(node_query_expand_retry(mock_state))
