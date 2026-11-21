import sys

from common.logging.logger import node_log, logger, step_log
from processor.query_processor.state import QueryGraphState
from utils.clients.mongo_parent_store import fetch_parent_docs_by_ids
from utils.lm.reranker_utils import compute_token_number, get_reranker_model
from utils.task_utils import add_running_task, add_done_task

# -----------------------------
# Rerank / TopK 全局常量（不从 state 读取）
# -----------------------------
# 动态 TopK 硬上限：最多取前 N 条（<=10）
RERANK_MAX_TOPK: int = 10
# 最小 TopK：至少保留前 N 条（>=1，且 <= RERANK_MAX_TOPK）
RERANK_MIN_TOPK: int = 1
# 断崖阈值（相对）
RERANK_GAP_RATIO: float = 0.25
# 断崖阈值（绝对）
RERANK_GAP_ABS: float = 0.5

RERANK_MAX_INPUT_TOKENS: int = 512  # reranker模型的上下窗口
RERANK_SUMMARY_CHAR_RATIO: float = 1.3  # 经验值! 算token -> 字符串
RERANK_MIN_SUMMARY_CHARS: int = 50  # 最低压缩的字符数量
# 断崖除法保护：分母最小绝对值，杜绝 score=0 时除零 / 无穷大
RERANK_SCORE_EPSILON: float = 1e-6


@step_log("step_1_validate_and_get_data")
def step_1_validate_and_get_data(state):
    """
    获取精排所需数据（不做强校验：任一路为空都只降级，绝不中断主问答链路）
    :param state:
    :return: (rrf_chunks, web_search_docs, kg_docs, rewritten_query)
    """
    rrf_chunks = state.get("rrf_chunks") or []
    web_search_docs = state.get("web_search_docs") or []
    kg_docs = state.get("kg_docs") or []
    rewritten_query = state.get("rewritten_query") or ""

    if not rewritten_query:
        logger.warning("rewritten_query 为空，精排将以空查询打分（不中断链路）")
    if not (rrf_chunks or web_search_docs or kg_docs):
        logger.warning("rrf_chunks / web_search_docs / kg_docs 全部为空，精排将返回空结果")

    return rrf_chunks, web_search_docs, kg_docs, rewritten_query


@step_log("step_2_merge_rrf_and_web")
def step_2_merge_rrf_and_web(rrf_chunks, web_search_docs, kg_docs=None):
    """
        对 rrf / web / kg 三路结果进行对齐（统一数据结构）
    :param rrf_chunks:        RRF 融合后的切片（Milvus 子块，携带 parent_id）
    :param web_search_docs:   MCP 联网搜索文档（title / url / snippet）
    :param kg_docs:           知识图谱通道文档
    :return: list[{"title","text","score","type","url","chunk_id","parent_id","item_name","file_title"}]
    """
    # 用于存放合并的结果
    merged_list: list[dict] = []

    # 对rrf融合的结果进行遍历
    for chunk in (rrf_chunks or []):
        if not isinstance(chunk, dict):
            continue
        merged_list.append({
            "title": chunk.get("title"),
            "text": chunk.get("content") or chunk.get("text") or "",
            "score": 0.0,
            "type": chunk.get("type") or "milvus",
            "url": chunk.get("url") or "",
            "chunk_id": chunk.get("chunk_id"),
            "parent_id": chunk.get("parent_id"),
            "item_name": chunk.get("item_name"),
            "file_title": chunk.get("file_title"),
        })

    # 对网络搜索的结果进行遍历
    for doc in (web_search_docs or []):
        if not isinstance(doc, dict):
            continue
        merged_list.append({
            "title": doc.get("title"),
            "text": doc.get("snippet") or doc.get("text") or "",
            "score": 0.0,
            "type": "web",
            "url": doc.get("url"),
            "chunk_id": doc.get("chunk_id"),
            "parent_id": doc.get("parent_id"),
            "item_name": doc.get("item_name"),
            "file_title": doc.get("file_title"),
        })

    # 对知识图谱通道的结果进行遍历
    for doc in (kg_docs or []):
        if not isinstance(doc, dict):
            continue
        merged_list.append({
            "title": doc.get("title") or doc.get("entity_name"),
            "text": doc.get("text") or doc.get("content") or doc.get("description") or "",
            "score": 0.0,
            "type": "kg",
            "url": doc.get("url") or "",
            "chunk_id": doc.get("chunk_id"),
            "parent_id": doc.get("parent_id"),
            "item_name": doc.get("item_name"),
            "file_title": doc.get("file_title"),
        })

    logger.info(
        f"完成三路数据融合 rrf:{len(rrf_chunks or [])} web:{len(web_search_docs or [])} "
        f"kg:{len(kg_docs or [])}, 融合后的数量:{len(merged_list)}"
    )
    return merged_list


def _safe_token_len(text) -> int:
    """
    计算文本 token 长度；tokenizer 不可用（离线/模型未下载）时按 1字符≈1.3token 的经验值估算
    """
    content = "" if text is None else str(text)
    try:
        return int(compute_token_number(content))
    except Exception as e:
        logger.warning(f"tokenizer 不可用，按字符数估算 token（已降级）：{e}")
        return int(len(content) * RERANK_SUMMARY_CHAR_RATIO)


@step_log("step_3_create_question_answer_pair")
def step_3_create_question_answer_pair(merged_list, rewritten_query):
    """
        拼接问题 + 答案，并按 reranker 上下文窗口做「硬截断」

        说明：原实现的串行 LLM 切片压缩（每条超长切片一次 LLM 调用）已彻底移除——
        它会让精排耗时随候选条数线性膨胀，且属于单点故障。此处改为确定性的字符截断：
        token 预算 = RERANK_MAX_INPUT_TOKENS - 4(特殊标记) - 问题token
        字符上限   = 预算 / RERANK_SUMMARY_CHAR_RATIO（1字符≈1.3token 的经验值）
    :param merged_list:       合并之后的数据
    :param rewritten_query:   提问的问题
    :return:    list[list[str]]     例如: [[问题,答案1],[问题,答案2],...]
    """
    # 用于存储要返回的数据
    question_answer_pair: list[list[str]] = []

    # 计算出问题消耗的token长度
    question_token_len = _safe_token_len(rewritten_query)
    # 答案可用 token 预算（<s>问题<s><s>答案<s> 需要预留 4 个特殊标记）
    answer_token_budget = RERANK_MAX_INPUT_TOKENS - 4 - question_token_len

    for chunk in (merged_list or []):
        answer = chunk.get("text") or ""

        # 预算不足时保底使用最低字符数，避免出现过短或负数上限
        if answer_token_budget <= 0:
            max_answer_chars = RERANK_MIN_SUMMARY_CHARS
        else:
            max_answer_chars = max(
                int(answer_token_budget / RERANK_SUMMARY_CHAR_RATIO),
                RERANK_MIN_SUMMARY_CHARS,
            )

        # 超长直接硬截断（确定性、零外部依赖、零 LLM 调用）
        if len(answer) > max_answer_chars:
            logger.debug(f"切片过长，硬截断：{len(answer)} -> {max_answer_chars} 字符")
            answer = answer[:max_answer_chars]
            # 同步回写，保证下游答案生成与打分看到同一份文本
            chunk["text"] = answer

        question_answer_pair.append([rewritten_query, answer])

    return question_answer_pair


def _score_pairs_safely(question_answer_pair):
    """
    精排打分（安全封装）

    1. 优先使用 utils.lm.reranker_utils.score_pairs_safely（若该工具函数已就绪）；
    2. 该函数不存在或调用失败时，回退到 get_reranker_model().compute_score；
    3. compute_score 返回单个标量（仅一条 pair）时统一包装为 list，避免 zip 截断打分。
    :param question_answer_pair: [[问题,答案], ...]
    :return: list[float]，长度与入参一致；无法打分返回 None（调用方按原顺序降级）
    """
    # 延迟导入：避免 reranker 工具模块在测试环境未升级时影响本节点导入
    score_fn = None
    try:
        from utils.lm import reranker_utils as _ru
        score_fn = getattr(_ru, "score_pairs_safely", None)
    except Exception as e:
        logger.warning(f"score_pairs_safely 不可导入，回退 compute_score：{e}")

    if callable(score_fn):
        try:
            scores = score_fn(question_answer_pair)
            return _normalize_scores(scores, len(question_answer_pair))
        except Exception as e:
            logger.error(f"score_pairs_safely 执行失败，回退 compute_score：{e}", exc_info=True)

    try:
        rerank_model = get_reranker_model()
        scores = rerank_model.compute_score(question_answer_pair, normalize=True)
        return _normalize_scores(scores, len(question_answer_pair))
    except Exception as e:
        logger.error(f"精排打分失败，将按 RRF 原顺序降级返回：{e}", exc_info=True)
        return None


def _normalize_scores(scores, expected_len: int):
    """将标量 / numpy 数组 / list 统一为 list[float]，长度不足时补 0.0"""
    if scores is None:
        return None
    # 单标量兼容：compute_score 对单条 pair 可能直接返回 float
    if isinstance(scores, (int, float)):
        return [float(scores)]
    try:
        normalized = [float(s) for s in scores]
    except Exception:
        try:
            normalized = [float(s) for s in list(scores)]
        except Exception as e:
            logger.warning(f"精排分值无法转换为 float 列表：{e}")
            return None
    if len(normalized) < expected_len:
        normalized.extend([0.0] * (expected_len - len(normalized)))
    return normalized[:expected_len]


@step_log("step_4_list_score_and_rank")
def step_4_list_score_and_rank(merged_list, question_answer_pair):
    """
        调用rerank模型进行打分操作
    :param merged_list:
    :param question_answer_pair:
    :return:
    """
    # 调用rerank模型进行打分
    score_list = _score_pairs_safely(question_answer_pair)
    logger.debug(f"完成了数据打分:{score_list}")

    if score_list:
        # 对score_list 和merged_list进行拉链操作
        for score, chunk in zip(score_list, merged_list):
            chunk["score"] = score
    else:
        # 打分不可用时保留融合顺序，分值置 0，后续断崖检测自然退化为「不截断」
        logger.warning("精排分值不可用，按 RRF 融合顺序降级返回（score=0.0）")
        for chunk in merged_list:
            chunk["score"] = 0.0

    logger.debug(f"未排序之前的合并列表:{merged_list}")
    merged_list.sort(key=lambda c: c.get('score', 0.0) or 0.0, reverse=True)
    logger.debug(f"排序之后的合并列表:{merged_list}")


@step_log("step_5_dynamic_topk")
def step_5_dynamic_topk(merged_list):
    """
        动态topk截取
    :param merged_list:  已经打完分并且排好序的list
    :return:      截取后的内容
    """
    max_topk = min(RERANK_MAX_TOPK, len(merged_list))
    min_topk = RERANK_MIN_TOPK
    topk = max_topk
    # 注意：max_topk < min_topk  说明返回的结果条数小于 最小要展示chunk ，不需要截取
    if max_topk > min_topk:
        for index in range(min_topk - 1, max_topk - 1):
            # 当前要比较的元素
            current = merged_list[index]
            next = merged_list[index + 1]
            # 获取元素之间分值差
            diff = (current.get("score", 0.0) or 0.0) - (next.get("score", 0.0) or 0.0)
            # 获取元素之间分值差百分比：分母做绝对值 + eps 保护，杜绝除零 / 负分导致的误判
            denominator = max(abs(current.get("score", 0.0) or 0.0), RERANK_SCORE_EPSILON)
            ratio = diff / denominator

            if diff > RERANK_GAP_ABS or ratio > RERANK_GAP_RATIO:
                topk = index + 1
                logger.debug(
                    f"下标:{index}位置发生了断崖!当前值:{current.get('score')},下一个值:{next.get('score', 0.0)}")
                break

    reranked_docs:list[dict] = merged_list[:topk]

    return reranked_docs


@step_log("step_6_expand_parent_docs")
def step_6_expand_parent_docs(reranked_docs):
    """
        Small-to-Big：用 parent_id 回捞完整父章节 / 完整表格，替换子块文本并去重

        MongoDB 不可用 / 父块缺失时静默保留子块原文，绝不中断主链路。
    :param reranked_docs: 断崖截断后的子块列表
    :return: 父块上下文扩展并去重后的列表
    """
    if not reranked_docs:
        return []

    # 收集非空 parent_id（去重，保持确定性）
    parent_ids: list[str] = []
    for doc in reranked_docs:
        parent_id = doc.get("parent_id")
        if parent_id is None:
            continue
        pid = str(parent_id).strip()
        if pid and pid not in parent_ids:
            parent_ids.append(pid)

    if not parent_ids:
        logger.debug("本批次没有 parent_id 字段，跳过父块回捞（保留子块原文）")
        return reranked_docs

    try:
        # 批量回捞：失败返回 {}，调用方保留子块原文
        parent_map = fetch_parent_docs_by_ids(parent_ids) or {}
    except Exception as e:
        logger.error(f"父块回捞失败，保留子块原文（已降级）：{e}", exc_info=True)
        parent_map = {}

    if not parent_map:
        logger.info(f"父块回捞无命中（请求 {len(parent_ids)} 个 parent_id），保留子块原文")
        return reranked_docs

    expanded_count = 0
    deduped: list[dict] = []
    seen_parent: set = set()

    for doc in reranked_docs:
        parent_id = doc.get("parent_id")
        pid = str(parent_id).strip() if parent_id is not None else ""

        parent = parent_map.get(pid) if pid else None
        parent_text = (parent.get("text") or "").strip() if parent else ""

        if parent_text:
            # 同一父块只保留分值最高（排序后的首条）的一份，避免重复章节撑爆上下文
            if pid in seen_parent:
                logger.debug(f"父块 {pid} 重复命中，已去重丢弃低分副本 chunk_id={doc.get('chunk_id')}")
                continue
            seen_parent.add(pid)

            # 用父块完整文本替换子块文本，同时保留子块原文与溯源字段
            doc["child_text"] = doc.get("text") or ""
            doc["text"] = parent_text
            doc["is_parent_expanded"] = True
            doc["parent_title"] = parent.get("parent_title") or doc.get("parent_title")
            expanded_count += 1

        deduped.append(doc)

    logger.info(
        f"Small-to-Big 父块回捞完成：请求 {len(parent_ids)} 个父块，命中 {len(parent_map)} 个，"
        f"替换子块 {expanded_count} 条，去重后 {len(deduped)} 条"
    )
    return deduped


@node_log("node_rerank")
def node_rerank(state: QueryGraphState):
    """
    节点功能：使用 Cross-Encoder 模型对 RRF 后的结果进行精确打分重排（8K 窗口），
    并对最终 TopK 做 Small-to-Big 父块回捞。
    任一通道为空 / 打分模型不可用 / MongoDB 不可用，均只降级，绝不中断主问答链路。
    """
    # TODO 1. 添加节点到运行时列表
    add_running_task(state["session_id"], sys._getframe().f_code.co_name, state.get("is_stream"))

    # TODO 2. 从状态中获取数据（不做强校验，全空则优雅返回空结果）
    rrf_chunks, web_search_docs, kg_docs, rewritten_query = step_1_validate_and_get_data(state)

    # TODO 3. 将 rrf / web / kg 三路结果进行对齐---统一数据结构
    merged_list = step_2_merge_rrf_and_web(rrf_chunks, web_search_docs, kg_docs)

    # 全空：优雅降级，避免下游 Answer 节点拿到 None
    if not merged_list:
        logger.info("三路通道均无可用文档，精排返回空结果（优雅降级）")
        state["reranked_docs"] = []
        add_done_task(state['session_id'], sys._getframe().f_code.co_name, state.get("is_stream"))
        return {"reranked_docs": []}

    # TODO 4. 封装问题-答案对（超长硬截断，不再串行调用 LLM 压缩）
    question_answer_pair: list[list[str]] = step_3_create_question_answer_pair(merged_list, rewritten_query)
    # TODO 5. 使用重排序模型 进行打分并排序
    step_4_list_score_and_rank(merged_list, question_answer_pair)
    # TODO 6. 动态topk---断崖检测
    reranked_docs = step_5_dynamic_topk(merged_list)
    # TODO 7. Small-to-Big：回捞完整父章节 / 完整表格并去重
    reranked_docs = step_6_expand_parent_docs(reranked_docs)
    # TODO 8. 更新状态  reranked_docs
    state["reranked_docs"] = reranked_docs
    # TODO 9. 添加节点到已完成列表
    add_done_task(state['session_id'], sys._getframe().f_code.co_name, state.get("is_stream"))
    return state


if __name__ == "__main__":
    mock_rrf_chunks = [
        {"chunk_id": "local_1", "content": "RRF是一种倒数排名融合算法", "title": "算法介绍", "parent_id": "p1"},
        {"chunk_id": "local_2", "content": "BGE是一个强大的重排序模型", "title": "模型介绍", "parent_id": "p2"},
        {"chunk_id": "local_3", "content": "路漫漫其修远兮，吾将上下而求索路漫漫其修远兮", "title": "励志诗句"},
        {"chunk_id": "local_4", "content": "尚硅谷-让天下没有难学的技术", "title": "广告"}
    ]
    mock_web_docs = [
        {"title": "Rerank技术详解", "url": "http://web.com/1", "snippet": "Rerank即重排序，常用于RAG系统的第二阶段"},
    ]
    mock_kg_docs = [
        {"title": "RRF 实体", "text": "RRF（Reciprocal Rank Fusion）是排名融合算法"},
    ]
    mock_state = {
        "session_id": "test_rerank_session",
        "rewritten_query": "什么是RRF和Rerank？",
        "rrf_chunks": mock_rrf_chunks,
        "web_search_docs": mock_web_docs,
        "kg_docs": mock_kg_docs,
        "is_stream": False,
    }
    result = node_rerank(mock_state)
    print(result)
