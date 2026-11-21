"""
查询主图（Query Graph）编排

拓扑（V2.1 企业级）：
    START
      └─ node_item_name_confirm
           ├─(已有答案：反问/拒答)──────────────────────────────┐
           └─ node_intent_router                                │
                 ├─(cache_hit)──────────────────────────────┐   │
                 └─ 四路并行检索                             │   │
                      ├─ node_search_embedding ─┐            │   │
                      ├─ node_search_embedding_hyde ─┤        │   │
                      ├─ node_web_search_mcp ───────────┐     │   │
                      └─ node_query_kg ─────────────────┐│     │   │
                                                        ││     │   │
                      node_rrf（仅融合本地向量 + HyDE）◄─┘│     │   │
                            └─ node_rerank（融合 RRF + Web + KG + 父块回捞）◄─┘
                                  ├─(低分且 retry_count < 1) node_query_expand_retry
                                  │        └─ 再次扇出四路检索（条件边返回节点列表）
                                  └─(否则) node_answer_output
                                                └─ END

说明：
1. node_rrf 只负责本地向量 + HyDE 的倒数排名融合；
2. node_rerank 汇聚 RRF / Web / KG 三路并做 Small-to-Big 父块回捞；
3. 反思重检最多 1 次（retry_count 熔断），重检后 route_mode 升级为 standard 并清理首轮脏状态。
"""

from langgraph.constants import END
from langgraph.graph import StateGraph

from processor.query_processor.nodes.node_answer_output import node_answer_output
from processor.query_processor.nodes.node_intent_router import node_intent_router
from processor.query_processor.nodes.node_item_name_confirm import node_item_name_confirm
from processor.query_processor.nodes.node_query_expand_retry import (
    node_query_expand_retry,
    should_retry,
)
from processor.query_processor.nodes.node_query_kg import node_query_kg
from processor.query_processor.nodes.node_rerank import node_rerank
from processor.query_processor.nodes.node_rrf import node_rrf
from processor.query_processor.nodes.node_search_embedding import node_search_embedding
from processor.query_processor.nodes.node_search_embedding_hyde import node_search_embedding_hyde
from processor.query_processor.nodes.node_web_search_mcp import node_web_search_mcp
from processor.query_processor.state import QueryGraphState

# 四路并行检索通道（本地向量 / HyDE / MCP 联网 / 知识图谱）
SEARCH_CHANNELS = (
    "node_search_embedding",
    "node_search_embedding_hyde",
    "node_web_search_mcp",
    "node_query_kg",
)

# 创建主图对象
builder = StateGraph(QueryGraphState)

# 添加节点
builder.add_node("node_item_name_confirm", node_item_name_confirm)
builder.add_node("node_intent_router", node_intent_router)
builder.add_node("node_search_embedding", node_search_embedding)
builder.add_node("node_search_embedding_hyde", node_search_embedding_hyde)
builder.add_node("node_web_search_mcp", node_web_search_mcp)
builder.add_node("node_query_kg", node_query_kg)
builder.add_node("node_rrf", node_rrf)
builder.add_node("node_rerank", node_rerank)
builder.add_node("node_query_expand_retry", node_query_expand_retry)
builder.add_node("node_answer_output", node_answer_output)

# ---添加边---
# 设置起始节点
builder.set_entry_point("node_item_name_confirm")


# 定义路由函数：实体确认后
def after_node_item_name_confirm(state: QueryGraphState):
    """
    实体确认节点的分支逻辑。

    这主要发生在 node_item_name_confirm 节点无法直接确定唯一的商品型号，从而需要「反问用户」或「拒绝回答」的场景：
    1. 多选一（反问用户）：置信度不足时生成反问句作为 answer，直接输出；
    2. 查无此人（拒绝回答）：库中无此商品或评分过低时生成拒绝句，直接输出。
    两种情况都不需要进入检索流程，直接短路至答案输出。
    """
    if state.get("answer"):
        return "node_answer_output"

    return "node_intent_router"


builder.add_conditional_edges(
    "node_item_name_confirm",
    after_node_item_name_confirm,
    {
        "node_answer_output": "node_answer_output",
        "node_intent_router": "node_intent_router",
    },
)


# 定义路由函数：意图路由后
def after_node_intent_router(state: QueryGraphState):
    """
    意图路由分支逻辑：
    - 语义缓存命中（route_mode=cache_hit）或已有答案：直达答案输出，彻底跳过四路检索；
    - 未命中：按路由模式并行扇出四路检索（fast 模式由各节点自行跳过 HyDE / 联网 / 图谱）。
    """
    if state.get("answer") or state.get("route_mode") == "cache_hit":
        return "node_answer_output"

    return list(SEARCH_CHANNELS)


builder.add_conditional_edges(
    "node_intent_router",
    after_node_intent_router,
    {
        "node_answer_output": "node_answer_output",
        "node_search_embedding": "node_search_embedding",
        "node_search_embedding_hyde": "node_search_embedding_hyde",
        "node_web_search_mcp": "node_web_search_mcp",
        "node_query_kg": "node_query_kg",
    },
)

# 本地向量 + HyDE → RRF 融合（Web / KG 不参与 RRF，交由精排统一合并）
# 多起点写法（list）表达「等待全部上游完成」的汇聚语义：
# 若拆成多条单起点 add_edge，节点会被每个上游分别触发、重复执行（并触发并发写冲突）。
builder.add_edge(["node_search_embedding", "node_search_embedding_hyde"], "node_rrf")

# RRF / Web / KG 三路汇聚到精排（精排节点等待全部上游完成后再执行一次）
builder.add_edge(["node_rrf", "node_web_search_mcp", "node_query_kg"], "node_rerank")


# 定义路由函数：精排后
def after_node_rerank(state: QueryGraphState):
    """
    精排后分支逻辑：
    - 最高分 < 0.40 且 retry_count < 1：进入反思重检（扩展问题 + 清理首轮脏状态）；
    - 否则（含已重检一轮）：直接生成答案，杜绝无限重检。
    """
    if should_retry(state):
        return "node_query_expand_retry"

    return "node_answer_output"


builder.add_conditional_edges(
    "node_rerank",
    after_node_rerank,
    {
        "node_query_expand_retry": "node_query_expand_retry",
        "node_answer_output": "node_answer_output",
    },
)

# 反思重检后再次并行扇出四路检索（retry_count 已自增，第二轮精排后必然进入答案输出）
# 说明：当前 langgraph 版本 add_edge 的多目标语义是「多个起点 → 一个终点」，
# 单节点扇出多目标必须走返回节点列表的条件边。
def after_node_query_expand_retry(state: QueryGraphState):
    """反思重检后重新扇出全部检索通道（route_mode 已升级为 standard）"""
    return list(SEARCH_CHANNELS)


builder.add_conditional_edges(
    "node_query_expand_retry",
    after_node_query_expand_retry,
    {
        "node_search_embedding": "node_search_embedding",
        "node_search_embedding_hyde": "node_search_embedding_hyde",
        "node_web_search_mcp": "node_web_search_mcp",
        "node_query_kg": "node_query_kg",
    },
)

# 答案输出后结束
builder.add_edge("node_answer_output", END)

# 编译（compile 阶段不访问任何外部服务；Langfuse 未配置时回调为 None）
query_app = builder.compile()
