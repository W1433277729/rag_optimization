"""
答案生成与角标溯源节点（node_answer_output）

核心职责：
1. **无召回友好拒答**：精排结果为空 / 核心字段缺失时输出统一拒答话术，绝不抛异常中断主链路；
2. **角标溯源**：为每条参考切片 / 表格 / 图谱三元组分配 [1][2] 角标，写入 state["citations"]，
   并随 Prompt 一起下发，要求模型在结论句末标注真实角标；
3. **语义缓存回写**：非缓存命中且存在有效召回时，复用 state["query_dense_vector"] 回写
   semantic_cache.store()（不重复 Embedding）；
4. **Langfuse 全链路追踪**：LLM 调用透传 CallbackHandler（未配置/异常时自动降级为无回调）；
5. **结构化指标打点**：调用 record_rag_metrics 记录 route_mode / latency / top_score /
   retry_count / cache_hit，观测失败不影响主链路。

所有旁路能力（缓存、追踪、指标、历史写入）均为「尽力而为」：失败只记日志，不影响答案返回。
"""

import re
import sys
import time
from typing import Any

from common.logging.logger import logger, node_log, step_log
from processor.query_processor.state import QueryGraphState
from utils.cache.semantic_cache import semantic_cache
from utils.clients.mongo_history_utils import save_chat_message, get_recent_messages
from utils.lm.lm_utils import get_llm_client
from utils.load_prompt import load_prompt
from utils.observability.tracing import (
    consume_query_start,
    get_langfuse_callback,
    record_rag_metrics,
)
from utils.sse_utils import push_to_session, SSEEvent
from utils.task_utils import add_running_task, add_done_task

# 无召回时的统一友好拒答话术（不写入语义缓存，避免把拒答固化成缓存）
REFUSAL_ANSWER = (
    "抱歉，当前知识库中未检索到与该问题相关的内容。"
    "您可以补充产品型号、换个问法，或联系管理员确认相关文档是否已入库。"
)

# 角标引用片段的最大字符数（写回 state["citations"] 供前端展示/审计）
CITATION_SNIPPET_CHARS = 200
# 参考来源类型标签
SOURCE_WEB = "联网搜索"
SOURCE_KG = "知识图谱(三元组)"
SOURCE_TABLE = "知识库(表格)"
SOURCE_CHUNK = "知识库(切片)"


def _safe_text(value) -> str:
    """任意值安全转字符串（None -> 空串）"""
    if value is None:
        return ""
    try:
        return str(value)
    except Exception:
        return ""


def _format_score(score) -> str:
    """分值格式化：异常/None 统一显示「未知」，避免 Prompt 渲染出 NaN"""
    try:
        if score is None:
            return "未知"
        return f"{float(score):.4f}"
    except (TypeError, ValueError):
        return "未知"


def _max_doc_score(docs) -> float:
    """取文档列表中的最高分（用于指标打点），空列表返回 0.0"""
    if not docs:
        return 0.0
    scores = []
    for doc in docs:
        if not isinstance(doc, dict):
            continue
        try:
            scores.append(float(doc.get("score") or 0.0))
        except (TypeError, ValueError):
            scores.append(0.0)
    return max(scores) if scores else 0.0


@step_log("step_1_has_answer")
def step_1_has_answer(state):
    """状态中是否已有直接答案（缓存命中 / 上游反问 / 拒答）"""
    answer = state.get("answer")
    return True if answer else False


@step_log("step_2_validate_and_get_data")
def step_2_validate_and_get_data(state: QueryGraphState):
    """
    读取生成答案所需数据（不做强校验：缺字段只降级为拒答，绝不抛异常）

    item_names 允许为空（反思重检会清空实体过滤），此时 Prompt 会提示按知识库全量可见范围作答。
    """
    reranked_docs = state.get("reranked_docs") or []
    session_id = state.get("session_id")
    item_names = state.get("item_names") or []
    rewritten_query = state.get("rewritten_query") or state.get("original_query") or ""
    is_stream = state.get("is_stream", False)
    route_mode = state.get("route_mode") or "standard"

    if not reranked_docs:
        logger.warning("答案节点：无有效召回文档，将输出友好拒答（不中断主链路）")
    if not rewritten_query:
        logger.warning("答案节点：rewritten_query 与 original_query 均为空，将按拒答处理")
    if not session_id:
        logger.warning("答案节点：session_id 为空，历史记录与进度推送将降级")

    return reranked_docs, session_id, item_names, rewritten_query, is_stream, route_mode


@step_log("step_2b_build_refusal_answer")
def step_2b_build_refusal_answer(session_id, is_stream) -> str:
    """
    构造友好拒答答案

    流式场景下同样推送 DELTA，保证前端拿到一致的首字节反馈（而非空流）。
    """
    if is_stream:
        try:
            push_to_session(session_id=session_id, event=SSEEvent.DELTA, data={"delta": REFUSAL_ANSWER})
        except Exception as e:
            logger.warning(f"答案节点：拒答内容流式推送失败（已忽略）：{e}")
    return REFUSAL_ANSWER


@step_log("step_3_get_history_by_session_id")
def step_3_get_history_by_session_id(session_id):
    """根据 session_id 获取并过滤历史对话（Mongo 不可用时降级为空历史）"""
    if not session_id:
        return []
    try:
        history_list: list[dict[str, Any]] = get_recent_messages(session_id) or []
    except Exception as e:
        logger.warning(f"答案节点：读取历史对话失败，按无历史继续（不影响答案生成）：{e}")
        return []
    logger.debug(f"根据:{session_id}查询到的聊天记录:{len(history_list)}")
    # 过滤出有效的历史记录     有效:记录中的item_name不能为空
    history_list = [item for item in history_list if item.get("item_names")]
    logger.debug(f"根据:{session_id}过滤后的有效聊天记录:{len(history_list)}")
    return history_list


def _doc_source_label(doc: dict) -> str:
    """判定参考来源类型：联网 / 图谱三元组 / 表格 / 普通切片"""
    doc_type = _safe_text(doc.get("type")).strip().lower()
    if doc_type == "web":
        return SOURCE_WEB
    if doc_type == "kg":
        return SOURCE_KG
    part = _safe_text(doc.get("part")).strip().lower()
    text = _safe_text(doc.get("text") or doc.get("content")).lstrip()
    if doc_type == "table" or part == "table" or text.startswith("|"):
        return SOURCE_TABLE
    return SOURCE_CHUNK


@step_log("step_4_build_context_and_citations")
def step_4_build_context_and_citations(reranked_docs):
    """
    构建带角标的参考内容，并生成结构化 citations

    角标规则：只对「有正文」的文档编号，编号连续（[1][2]...），与 citations.index 严格一致，
    杜绝 Prompt 里出现无对应来源的空角标。

    :return: (context: str, citations: list[dict])
    """
    context_lines: list[str] = []
    citations: list[dict] = []

    for doc in reranked_docs or []:
        if not isinstance(doc, dict):
            continue
        text = _safe_text(doc.get("text") or doc.get("content")).strip()
        if not text:
            # 空正文不分配角标（避免模型引用空来源）
            continue

        index = len(citations) + 1
        source = _doc_source_label(doc)

        # ---- 追加到 Prompt 参考内容（每条以 [序号] 开头，便于模型标注角标）----
        context_lines.append(
            f"[{index}] 标题:{doc.get('title') or '未命名'} | 数据来源:{source} | "
            f"相关度:{_format_score(doc.get('score'))} | 参考内容:{text}"
        )

        # ---- 结构化溯源信息（写入 state["citations"]）----
        citations.append({
            "index": index,
            "type": doc.get("type"),
            "source": source,
            "title": doc.get("title"),
            "score": doc.get("score"),
            "chunk_id": doc.get("chunk_id"),
            "parent_id": doc.get("parent_id"),
            "item_name": doc.get("item_name"),
            "file_title": doc.get("file_title"),
            "url": doc.get("url") or "",
            "snippet": text[:CITATION_SNIPPET_CHARS],
        })

    context = "\n".join(context_lines)
    logger.info(f"答案节点：完成角标溯源，参考来源数量:{len(citations)}")
    return context, citations


def _format_citation_index(citations) -> str:
    """把 citations 渲染为 Prompt 中的「参考来源索引」区块文本"""
    if not citations:
        return "（本次回答没有可引用的来源，请直接友好拒答）"

    lines: list[str] = []
    for item in citations:
        parts = [f"[{item.get('index')}]", f"类型:{item.get('source')}"]
        if item.get("title"):
            parts.append(f"标题:{item.get('title')}")
        if item.get("item_name"):
            parts.append(f"商品:{item.get('item_name')}")
        if item.get("file_title"):
            parts.append(f"文件:{item.get('file_title')}")
        if item.get("parent_id"):
            parts.append(f"父块:{item.get('parent_id')}")
        if item.get("chunk_id"):
            parts.append(f"切片:{item.get('chunk_id')}")
        if item.get("url"):
            parts.append(f"链接:{item.get('url')}")
        lines.append(" | ".join(str(p) for p in parts))
    return "\n".join(lines)


def _build_history_text(history_list) -> str:
    """将历史对话渲染为 Prompt 文本（无历史时返回明确提示）"""
    if not history_list:
        return "没有有效的历史聊天记录!"

    history_text_list: list[str] = []
    for index, history_item in enumerate(history_list, start=1):
        item_names = history_item.get("item_names") or []
        item_names_text = ",".join(str(x) for x in item_names)
        if history_item.get("role") == "user":
            history_text_list.append(
                f"编号:{index},用户提问,原始问题:{history_item.get('text')},"
                f"重写后的问题:{history_item.get('rewritten_query')}，"
                f"关联item_name：{item_names_text}"
            )
        else:
            history_text_list.append(
                f"编号:{index},助手回答,重写问题:{history_item.get('rewritten_query')},"
                f"回答结果:{_safe_text(history_item.get('text'))[:50]},关联item_name:{item_names_text}"
            )
    return "\n".join(history_text_list)


@step_log("step_4b_create_answer_prompt")
def step_4b_create_answer_prompt(context, citations, history_list, item_names, rewritten_query) -> str:
    """组装答案 Prompt（含参考内容、角标索引、历史、实体与问题）"""
    history_text = _build_history_text(history_list)
    item_names_text = ",".join(str(x) for x in item_names) if item_names else "未指定（按知识库全量可见范围作答）"
    citation_list = _format_citation_index(citations)

    prompt_text = load_prompt(
        "answer_out",
        context=context,
        citation_list=citation_list,
        history=history_text,
        item_names=item_names_text,
        question=rewritten_query,
    )
    return prompt_text


def _build_llm_client_with_tracing(session_id, tenant_id, user_roles):
    """
    构造带 Langfuse 回调的 LLM 客户端

    观测属旁路能力：回调构建失败 / 带回调初始化失败，均降级为无回调客户端，绝不阻断答案生成。
    """
    callbacks = None
    try:
        handler = get_langfuse_callback(session_id, tenant_id, user_roles)
        if handler is not None:
            callbacks = [handler]
    except Exception as e:
        logger.warning(f"答案节点：Langfuse 回调构建失败，将不带追踪调用模型：{e}")

    if callbacks:
        try:
            return get_llm_client(callbacks=callbacks)
        except Exception as e:
            logger.warning(f"答案节点：带追踪回调初始化 LLM 失败，降级为无回调：{e}")
    return get_llm_client()


@step_log("step_5_call_llm_create_answer")
def step_5_call_llm_create_answer(answer_prompt, is_stream, session_id,
                                  tenant_id=None, user_roles=None):
    """调用大模型生成答案（流式推送 DELTA / 非流式整体返回）"""
    answer: str = ""
    # 获取模型客户端（带会话级 Langfuse 追踪；未配置时自动无回调）
    llm_model = _build_llm_client_with_tracing(session_id, tenant_id, user_roles)

    # 判断是不是流式处理
    if is_stream:
        # 流式处理，需要调用模型的stream方法来获取结果，并将结果通过SSE方式  推到客户端
        stream_res = llm_model.stream(answer_prompt)
        for chunk in stream_res:
            chunk_str = chunk.content
            # 将流式输出的内容 推到队列
            push_to_session(
                session_id=session_id,
                event=SSEEvent.DELTA,
                data={"delta": chunk_str}
            )
            answer += chunk_str
    else:
        # 非流式处理 直接调用模型的invoke方法，来获取结果
        reponse = llm_model.invoke(answer_prompt)
        answer = reponse.content
    return answer


@step_log("step_6_extract_chunk_and_url_image")
def step_6_extract_chunk_and_url_image(reranked_docs):
    """从精排结果中提取图片 URL（已检索子块 + 正文 Markdown 图片），按出现顺序去重"""
    image_urls: list[str] = []
    seen: set = set()

    def _append(url) -> None:
        cleaned = _safe_text(url).strip()
        if cleaned and cleaned not in seen:
            seen.add(cleaned)
            image_urls.append(cleaned)

    # 定义匹配图片的正则表达式
    rep = re.compile(r"\!\[.*?\]\((.*?)\)")
    # 对结果进行遍历
    for chunk in reranked_docs:
        if not isinstance(chunk, dict):
            continue
        url: str = chunk.get("url")
        text = chunk.get("text")

        if url and _safe_text(url).endswith((".png", ".jpg", ".gif", ".jpeg", ".svg")):
            _append(url)
        if text:
            for matched in rep.findall(_safe_text(text)):
                _append(matched)
    logger.info(f"完成切片中的图片提取,提取数量:{len(image_urls)},内容:{image_urls}")
    return image_urls


@step_log("step_7_save_assistant_message")
def step_7_save_assistant_message(state):
    """保存助手回答到 MongoDB（历史存储失败不得影响答案返回）"""
    try:
        save_chat_message(
            session_id=state.get("session_id"),
            role="assistant",
            text=state.get("answer"),
            rewritten_query=state.get("rewritten_query"),
            item_names=state.get("item_names"),
            image_urls=state.get("image_urls")
        )
    except Exception as e:
        logger.warning(f"答案节点：保存助手历史消息失败（已忽略，不影响答案返回）：{e}")


@step_log("step_8_store_semantic_cache")
def step_8_store_semantic_cache(state, answer, citations, image_urls) -> bool:
    """
    语义缓存回写（仅非缓存命中 + 有有效召回 + 有答案 + 有查询向量时）

    复用 state["query_dense_vector"]（由 node_intent_router 一次计算），不重复 Embedding；
    重检后向量被清理，此时跳过回写，避免把扩展问题的答案写到旧问题向量上。
    """
    route_mode = state.get("route_mode")
    reranked_docs = state.get("reranked_docs") or []

    if route_mode == "cache_hit":
        logger.debug("答案节点：本次为缓存命中，跳过缓存回写")
        return False
    if not reranked_docs:
        logger.info("答案节点：无有效召回结果，拒答/空答案不写入语义缓存")
        return False
    if not _safe_text(answer).strip():
        logger.info("答案节点：答案为空，跳过语义缓存回写")
        return False

    dense_vec = state.get("query_dense_vector") or []
    if not dense_vec:
        logger.info("答案节点：query_dense_vector 为空（如重检后已清理），跳过语义缓存回写")
        return False

    try:
        semantic_cache.store(
            state.get("tenant_id"),
            state.get("user_roles"),
            dense_vec,
            answer,
            citations or [],
            image_urls or [],
        )
        logger.info(f"答案节点：语义缓存回写完成，route_mode={route_mode}")
        return True
    except Exception as e:
        logger.warning(f"答案节点：语义缓存回写失败（已忽略，不影响答案返回）：{e}")
        return False


@step_log("step_9_record_rag_metrics")
def step_9_record_rag_metrics(state, reranked_docs, node_start_ts) -> None:
    """结构化 RAG 指标打点（延迟优先取意图路由记录的查询起点，缺失时回退节点耗时）"""
    route_mode = state.get("route_mode") or "standard"
    top_score = _max_doc_score(reranked_docs)
    retry_count = state.get("retry_count") or 0
    cache_hit = route_mode == "cache_hit"

    latency_ms = 0.0
    try:
        query_start_ts = consume_query_start(state.get("session_id"))
        if query_start_ts:
            latency_ms = max((time.time() - float(query_start_ts)) * 1000, 0.0)
        else:
            latency_ms = max((time.time() - float(node_start_ts)) * 1000, 0.0)
    except Exception as e:
        logger.debug(f"答案节点：延迟统计失败（已忽略）：{e}")

    try:
        record_rag_metrics(
            session_id=state.get("session_id"),
            route_mode=route_mode,
            latency_ms=latency_ms,
            top_score=top_score,
            retry_count=retry_count,
            cache_hit=cache_hit,
        )
    except Exception as e:
        # 监控打点失败绝不影响主链路
        logger.warning(f"答案节点：RAG 指标打点失败（已忽略）：{e}")


@node_log("node_answer_output")
def node_answer_output(state: QueryGraphState):
    """
    节点功能：进行过处理可以是流式输出可以整体输出！

    无召回 → 友好拒答；有召回 → 角标溯源 + 模型生成 + 缓存回写 + 指标打点。
    """
    node_start_ts = time.time()
    session_id = state.get("session_id")
    # TODO 1. 添加节点到运行时列表
    add_running_task(session_id, "node_answer_output", state.get("is_stream"))

    try:
        # TODO 2. 从状态中获取答案
        if not step_1_has_answer(state):
            # 状态中没有答案
            # TODO 3. 从状态中获取数据（不做强校验，绝不抛异常）
            (reranked_docs, session_id, item_names, rewritten_query,
             is_stream, route_mode) = step_2_validate_and_get_data(state)

            if not reranked_docs or not rewritten_query:
                # TODO 3.1 无有效召回 → 统一友好拒答（不调用模型、不写缓存）
                answer = step_2b_build_refusal_answer(session_id, is_stream)
                state["answer"] = answer
                state["image_urls"] = []
                state["citations"] = []
            else:
                # TODO 4. 根据 session_id 获取历史对话
                history_list = step_3_get_history_by_session_id(session_id)
                # TODO 5. 构建带角标的参考内容 + citations
                context, citations = step_4_build_context_and_citations(reranked_docs)
                # TODO 6. 拼接提示词
                answer_prompt: str = step_4b_create_answer_prompt(
                    context, citations, history_list, item_names, rewritten_query
                )
                # TODO 7. 调用模型获取 answer（流式时实时 push DELTA；带 Langfuse 追踪）
                answer: str = step_5_call_llm_create_answer(
                    answer_prompt, is_stream, session_id,
                    tenant_id=state.get("tenant_id"),
                    user_roles=state.get("user_roles"),
                )
                # TODO 8. 提取内容中的图片地址
                image_urls: list[str] = step_6_extract_chunk_and_url_image(reranked_docs)
                # TODO 9. 更新状态
                state["answer"] = answer
                state["image_urls"] = image_urls
                state["citations"] = citations

        # 兜底：保证 citations 始终为列表，避免前端/下游拿到 None
        if not isinstance(state.get("citations"), list):
            state["citations"] = []

        # TODO 10. 保存结果到 mongodb（失败只降级）
        step_7_save_assistant_message(state)
        # TODO 11. 语义缓存回写（跳过缓存命中 / 无召回 / 无向量场景）
        step_8_store_semantic_cache(
            state,
            state.get("answer"),
            state.get("citations"),
            state.get("image_urls"),
        )
        # TODO 12. 结构化 RAG 指标打点
        step_9_record_rag_metrics(state, state.get("reranked_docs") or [], node_start_ts)

        return state
    finally:
        # TODO 13. 添加节点到已完成列表（异常路径也必须清掉 running 状态，避免前端卡死）
        add_done_task(session_id, "node_answer_output", state.get("is_stream"))


if __name__ == "__main__":
    mock_reranked_docs = [
        {
            "chunk_id": "local_101",
            "type": "milvus",
            "title": "HAK 180 烫金机操作手册_v2.pdf",
            "score": 0.95,
            "text": """
            HAK 180 烫金机的操作面板位于机器正前方。
            具体的操作面板布局请参考下图：
            ![操作面板布局图](http://local-server/images/panel_view.jpg)
            """,
        },
        {
            "chunk_id": "local_102",
            "type": "table",
            "title": "HAK 180 参数表",
            "score": 0.88,
            "text": "| 参数 | 数值 |\n| --- | --- |\n| 功率 | 1800W |",
        },
    ]
    mock_history = [
        {"role": "user", "text": "你好，这款机器怎么用？", "rewritten_query": "HAK 180 烫金机的具体操作步骤和面板设置方法"},
    ]
    mock_state = {
        "session_id": "test_answer_session_001",
        "original_query": "HAK 180 烫金机怎么操作？",
        "rewritten_query": "HAK 180 烫金机的具体操作步骤和面板设置方法",
        "item_names": ["HAK 180 烫金机"],
        "history": mock_history,
        "reranked_docs": mock_reranked_docs,
        "is_stream": False,
        "answer": None,
        "tenant_id": "dept_a",
        "user_roles": ["rd", "public"],
        "route_mode": "standard",
        "query_dense_vector": [0.1, 0.2],
        "retry_count": 0,
    }
    print(node_answer_output(mock_state).get("citations"))
