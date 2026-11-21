"""
前置意图路由 + 语义缓存节点（node_intent_router）

在 node_item_name_confirm 之后、四路检索之前执行，承担三件事：
1. **一次向量、多处复用**：调用 generate_embeddings([query]) 算出问题稠密向量并写入
   state["query_dense_vector"]，供答案节点语义缓存回写复用（不在下游重复 Embedding）；
2. **语义缓存短路**：命中 semantic_cache（按 tenant + roles 命名空间隔离）时直接填回
   answer / citations / image_urls，置 route_mode="cache_hit"，由图拓扑直达 node_answer_output；
3. **意图分类路由**：deep_kg（多商品对比 / 故障·因果·排查·配件）> fast（短句单点参数查询）
   > standard（其余开放性问题），供下游检索通道按需开关（HyDE / MCP / KG）。

安全底线：
- 缓存查询异常、向量化异常均只降级（不缓存、按 standard 继续），绝不抛异常中断主链路；
- 不清空、不改写 tenant_id / user_roles，租户与 ACL 始终由 state 原样透传给检索层。
"""

import re
import sys

from common.logging.logger import logger, node_log, step_log
from processor.query_processor.state import QueryGraphState
from utils.cache.semantic_cache import semantic_cache
from utils.lm.embedding_utils import generate_embeddings
from utils.observability.tracing import mark_query_start
from utils.task_utils import add_done_task, add_running_task

# -------------------------- 路由模式常量 --------------------------
ROUTE_MODE_FAST = "fast"
ROUTE_MODE_STANDARD = "standard"
ROUTE_MODE_DEEP_KG = "deep_kg"
ROUTE_MODE_CACHE_HIT = "cache_hit"

# -------------------------- 意图关键词 --------------------------
# 多商品对比 / 选型：需要图谱补全实体关系
DEEP_KG_COMPARE_KEYWORDS = (
    "对比",
    "比较",
    "区别",
    "差异",
    "哪个好",
    "哪款好",
    "优缺点",
    "优劣",
    "怎么选",
    "选型",
    "vs",
)

# 故障 / 因果 / 排查 / 配件耗材：需要图谱沿关系链路推理
DEEP_KG_TROUBLESHOOT_KEYWORDS = (
    "故障",
    "报错",
    "错误码",
    "异常",
    "不工作",
    "无法工作",
    "无法启动",
    "失灵",
    "损坏",
    "原因",
    "为什么",
    "为何",
    "导致",
    "排查",
    "检修",
    "维修",
    "修理",
    "解决",
    "配件",
    "耗材",
    "零件",
    "更换",
    "替代",
    "兼容",
)

# 单点参数 / 开关 / 尺寸 / 保修：短句可走快车道（跳过 HyDE 与联网）
FAST_PARAM_KEYWORDS = (
    "参数",
    "规格",
    "功率",
    "电压",
    "电流",
    "尺寸",
    "重量",
    "容量",
    "接口",
    "开关",
    "保修",
    "质保",
    "售后",
    "频率",
    "温度",
    "分辨",
    "型号",
    "长度",
    "宽度",
    "高度",
    "厚度",
    "转速",
    "精度",
    "材质",
    "是否支持",
)

# 出现以下词说明是开放性 / 多步问题，不能走快车道
FAST_MULTI_INTENT_KEYWORDS = (
    "怎么",
    "如何",
    "步骤",
    "流程",
    "安装",
    "设置",
    "调试",
    "操作",
    "注意",
    "原因",
    "为什么",
    "对比",
    "区别",
    "排查",
    "维修",
    "故障",
)

# 快车道最长问题长度（去除空白后按字符计），超过则视为开放性问题
FAST_MAX_QUERY_CHARS = 24
# item_names 数量达到该值即视为多商品问题 → deep_kg
MULTI_ITEM_DEEP_KG_COUNT = 2


def _normalize_query(text) -> str:
    """问题文本归一化：去首尾空白，避免 None / 非字符串导致异常"""
    if text is None:
        return ""
    return str(text).strip()


def _compact_len(text: str) -> int:
    """去除所有空白后的字符数（中文短句判断更贴近真实长度）"""
    return len(re.sub(r"\s+", "", text or ""))


def _normalize_item_names(item_names) -> list:
    """item_names 归一化：兼容 None / 逗号分隔字符串 / 列表，去空去重"""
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


def classify_route_mode(query, item_names=None) -> str:
    """
    意图分类（纯函数，便于单测与复用）

    优先级：deep_kg > fast > standard
    - deep_kg：多商品（item_names >= 2）或命中对比 / 故障因果排查 / 配件词；
    - fast   ：短句（<= FAST_MAX_QUERY_CHARS）且命中单点参数词且不含开放性动词；
    - standard：其余开放性问题。
    """
    text = _normalize_query(query)
    if not text:
        return ROUTE_MODE_STANDARD

    lower_text = text.lower()
    names = _normalize_item_names(item_names)

    # 1. 多商品 → 必须借助图谱补全跨实体关系
    if len(names) >= MULTI_ITEM_DEEP_KG_COUNT:
        return ROUTE_MODE_DEEP_KG

    # 2. 对比 / 故障 / 因果 / 排查 / 配件词 → deep_kg
    for keyword in DEEP_KG_COMPARE_KEYWORDS + DEEP_KG_TROUBLESHOOT_KEYWORDS:
        if keyword.lower() in lower_text:
            return ROUTE_MODE_DEEP_KG

    # 3. 短句单点参数查询 → fast
    if _compact_len(text) <= FAST_MAX_QUERY_CHARS:
        has_param_keyword = any(k.lower() in lower_text for k in FAST_PARAM_KEYWORDS)
        has_multi_intent = any(k.lower() in lower_text for k in FAST_MULTI_INTENT_KEYWORDS)
        if has_param_keyword and not has_multi_intent:
            return ROUTE_MODE_FAST

    # 4. 其余开放性问题
    return ROUTE_MODE_STANDARD


@step_log("step_1_validate_and_get_data")
def step_1_validate_and_get_data(state):
    """
    读取路由所需上下文（不做强校验：缺字段只降级，不抛异常）

    :return: (session_id, query, tenant_id, user_roles, has_answer)
    """
    session_id = state.get("session_id")
    query = _normalize_query(state.get("rewritten_query") or state.get("original_query"))
    tenant_id = state.get("tenant_id")
    user_roles = state.get("user_roles")
    has_answer = bool(_normalize_query(state.get("answer")))
    if not query:
        logger.warning("意图路由：问题文本为空，将按 standard 路由（不中断主链路）")
    return session_id, query, tenant_id, user_roles, has_answer


@step_log("step_2_generate_query_dense_vector")
def step_2_generate_query_dense_vector(query: str) -> list:
    """
    生成问题稠密向量（写入 state["query_dense_vector"]，供缓存回写复用）

    向量化失败仅记录日志并返回空列表：缓存不写、检索节点各自降级，主链路继续。
    """
    if not query:
        return []
    try:
        result = generate_embeddings([query])
        dense_list = (result or {}).get("dense") or []
        if not dense_list:
            logger.warning("意图路由：向量化结果缺少 dense 通道，缓存能力已降级")
            return []
        dense_vec = dense_list[0]
        # 统一为 float 列表，便于语义缓存做余弦计算与 JSON 序列化
        return [float(x) for x in dense_vec]
    except Exception as e:
        logger.error(f"意图路由：问题向量生成失败，跳过语义缓存并继续检索：{e}", exc_info=True)
        return []


@step_log("step_3_lookup_semantic_cache")
def step_3_lookup_semantic_cache(tenant_id, user_roles, dense_vec):
    """
    查询租户隔离语义缓存

    :return: 命中返回 {"answer","citations","image_urls","score","cache_hit"}；未命中/异常返回 None
    """
    if not dense_vec:
        return None
    try:
        hit = semantic_cache.lookup(tenant_id, user_roles, dense_vec)
    except Exception as e:
        logger.warning(f"意图路由：语义缓存查询异常，按未命中继续（不影响主链路）：{e}")
        return None

    if not hit:
        return None
    # 空答案不允许作为命中结果回填，避免把历史失败/拒答固化成缓存命中
    if not _normalize_query(hit.get("answer")):
        logger.info("意图路由：缓存命中但答案为空，按未命中处理")
        return None
    return hit


@step_log("step_4_classify_route_mode")
def step_4_classify_route_mode(query: str, item_names) -> str:
    """路由分类步骤（封装纯函数，便于日志与单测）"""
    route_mode = classify_route_mode(query, item_names)
    logger.info(f"意图路由：问题「{query[:40]}」分类为 route_mode={route_mode}")
    return route_mode


@node_log("node_intent_router")
def node_intent_router(state: QueryGraphState):
    """
    节点：前置意图路由 + 语义缓存
    - 缓存命中：回填 answer/citations/image_urls 并置 route_mode="cache_hit"（图拓扑直达输出）；
    - 未命中：写入 query_dense_vector 并给出 fast / standard / deep_kg 路由；
    - 任何旁路异常都只降级，绝不抛 ValueError 中断主问答链路。
    """
    session_id = state.get("session_id")
    add_running_task(session_id, "node_intent_router", state.get("is_stream", False))
    # 记录查询开始时间（供答案节点计算端到端延迟；未命中/命中都会走到答案节点）
    try:
        mark_query_start(session_id)
    except Exception as e:
        logger.debug(f"意图路由：查询起始时间打点失败（已忽略）：{e}")

    # 默认安全增量：standard 路由 + 空向量（任何异常都返回它）
    safe_delta = {"route_mode": ROUTE_MODE_STANDARD, "query_dense_vector": []}

    try:
        _, query, tenant_id, user_roles, has_answer = step_1_validate_and_get_data(state)

        # 上游已给出反问/拒答（理论上被入口条件边短路），此处保持不检索、不缓存
        if has_answer:
            logger.info("意图路由：状态中已有答案，跳过向量化与缓存查询")
            return {"route_mode": state.get("route_mode") or ROUTE_MODE_STANDARD, "query_dense_vector": []}

        # 1) 先算一次向量（下游缓存回写复用）
        dense_vec = step_2_generate_query_dense_vector(query)
        safe_delta["query_dense_vector"] = dense_vec

        # 2) 语义缓存短路查询（tenant + roles 命名空间隔离）
        hit = step_3_lookup_semantic_cache(tenant_id, user_roles, dense_vec)
        if hit:
            logger.info(
                f"意图路由：语义缓存命中，session_id={session_id}, "
                f"相似度={hit.get('score')}，直接短路至答案输出"
            )
            return {
                "route_mode": ROUTE_MODE_CACHE_HIT,
                "query_dense_vector": dense_vec,
                "answer": hit.get("answer") or "",
                "citations": hit.get("citations") or [],
                "image_urls": hit.get("image_urls") or [],
            }

        # 3) 未命中 → 分类路由
        route_mode = step_4_classify_route_mode(query, state.get("item_names"))
        return {"route_mode": route_mode, "query_dense_vector": dense_vec}
    except Exception as e:
        # 路由/缓存属旁路能力，任何异常都回到 standard 正常检索
        logger.error(f"意图路由节点异常，已降级为 standard 正常检索：{e}", exc_info=True)
        return safe_delta
    finally:
        add_done_task(session_id, "node_intent_router", state.get("is_stream", False))


if __name__ == "__main__":
    # 本地轻量自测：只跑纯分类逻辑与空向量降级，不连接任何外部服务
    samples = [
        ("HAK 180 的功率是多少？", ["HAK 180 烫金机"]),
        ("HAK 180 和 HAK 190 有什么区别？", ["HAK 180 烫金机", "HAK 190 烫金机"]),
        ("烫金机报错 E01 怎么排查？", ["烫金机"]),
        ("HAK 180 怎么操作？", ["HAK 180 烫金机"]),
    ]
    for text, names in samples:
        print(text, "->", classify_route_mode(text, names))
