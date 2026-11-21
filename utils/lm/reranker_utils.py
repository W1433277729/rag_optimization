"""
Reranker 客户端（bge-reranker-v2-m3）。

设计目标（企业生产级）：
1. 双模式：`reranker_config.mode == "remote"` 走独立 HTTP 精排服务
   （兼容 TEI /rerank、Xinference、自建 pairs 批量打分 API），`local` 模式调用本地 FlagReranker；
2. 提供 `score_pairs_safely(pairs, max_length=2048) -> list[float]`：
   空输入返回 `[]`；单结果标量 `float` 自动包装为 `list[float]`；任何异常都不外抛，
   统一降级为中性分数，保证精排节点不会成为单点崩溃源；
3. 延迟导入 FlagEmbedding：remote 部署无需在业务进程加载 torch/transformers。
"""
import os
from typing import Any, Optional

from common.config.reranker_config import reranker_config
from common.logging.logger import logger

# -------------------------- 远程推理服务参数（可通过 .env 覆盖） --------------------------
_REMOTE_CONNECT_TIMEOUT = float(os.getenv("RERANKER_REMOTE_CONNECT_TIMEOUT") or "3")
_REMOTE_READ_TIMEOUT = float(os.getenv("RERANKER_REMOTE_READ_TIMEOUT") or "30")
_REMOTE_BATCH_SIZE = int(os.getenv("RERANKER_REMOTE_BATCH_SIZE") or "32")

_reranker_model = None
_http_session = None


# ==========================
# 连接池与请求基础能力
# ==========================
def _get_http_session():
    """获取全局 requests.Session 连接池单例；失败返回 None 供上层降级"""
    global _http_session
    if _http_session is not None:
        return _http_session
    try:
        import requests
        from requests.adapters import HTTPAdapter

        session = requests.Session()
        adapter = HTTPAdapter(pool_connections=8, pool_maxsize=32, max_retries=0)
        session.mount("http://", adapter)
        session.mount("https://", adapter)
        _http_session = session
        return _http_session
    except Exception as e:
        logger.error(f"[Reranker] 初始化HTTP连接池失败，将降级本地模型：{str(e)}")
        return None


def _build_headers() -> dict:
    """构造远程服务请求头，配置了 api_key 才注入 Bearer 鉴权"""
    headers = {"Content-Type": "application/json"}
    api_key = (reranker_config.remote_api_key or "").strip()
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    return headers


def _post_json(url: str, payload: dict) -> tuple[Optional[Any], str]:
    """
    发送一次 POST 请求。
    :return: (JSON 数据或 None, 状态标记 ok/http_4xx/http_5xx/network/no_session/bad_json)
    """
    session = _get_http_session()
    if session is None:
        return None, "no_session"
    try:
        resp = session.post(
            url,
            json=payload,
            headers=_build_headers(),
            timeout=(_REMOTE_CONNECT_TIMEOUT, _REMOTE_READ_TIMEOUT),
        )
    except Exception as e:
        logger.error(f"[Reranker] 远程精排服务请求异常：{url} -> {str(e)}")
        return None, "network"

    if resp.status_code >= 400:
        level = "http_4xx" if resp.status_code < 500 else "http_5xx"
        logger.warning(
            f"[Reranker] 远程精排服务返回异常状态：{resp.status_code}（{level}），"
            f"响应片段：{(resp.text or '')[:200]}"
        )
        return None, level

    try:
        return resp.json(), "ok"
    except Exception as e:
        logger.error(f"[Reranker] 远程精排响应不是合法JSON：{str(e)}")
        return None, "bad_json"


# ==========================
# 远程响应解析（多协议兼容）
# ==========================
def _extract_scores(payload: Any, expected: int) -> Optional[list]:
    """
    从不同协议响应中提取分数列表：
    - 自建 pairs 批量 API:  [0.9, 0.5] 或 {"scores": [...]}
    - TEI /rerank:         [{"index": 0, "score": 0.9}, ...]（乱序，需按 index 重排）
    - OpenAI 风格:          {"data": [{"index": 0, "relevance_score": 0.9}]}
    """
    raw = None
    if isinstance(payload, dict):
        if isinstance(payload.get("scores"), (list, tuple)):
            raw = payload["scores"]
        elif isinstance(payload.get("data"), (list, tuple)):
            raw = payload["data"]
        elif isinstance(payload.get("results"), (list, tuple)):
            raw = payload["results"]
    elif isinstance(payload, (list, tuple)):
        raw = payload

    if not isinstance(raw, (list, tuple)):
        return None

    # 纯分数数组
    if len(raw) == expected and all(isinstance(x, (int, float)) for x in raw):
        return [float(x) for x in raw]

    # 带 index 的结果对象（TEI/OpenAI 风格），按 index 回填，保证与输入 pairs 顺序对齐
    if len(raw) == expected and all(isinstance(x, dict) for x in raw):
        scores = [0.0] * expected
        for position, item in enumerate(raw):
            index = item.get("index", position)
            score = item.get("score", item.get("relevance_score"))
            try:
                scores[int(index)] = float(score)
            except (TypeError, ValueError):
                return None
        return scores

    # 单条输入时服务可能直接返回标量
    if expected == 1 and isinstance(payload, (int, float)):
        return [float(payload)]
    if expected == 1 and isinstance(payload, dict) and isinstance(payload.get("score"), (int, float)):
        return [float(payload["score"])]

    return None


def _remote_score_batch(pairs: list, max_length: int) -> Optional[list]:
    """
    单批次远程打分。请求体按「pairs 批量协议 → TEI query/texts → 通用 inputs」顺序尝试，
    仅 4xx（契约不一致）换格式；5xx/网络异常直接判定失败。
    """
    url = (reranker_config.remote_url or "").strip()
    queries = [pair[0] for pair in pairs]
    docs = [pair[1] for pair in pairs]

    variants = [
        # 自建批量 pairs API
        {"pairs": pairs, "max_length": max_length, "normalize": True},
        # 通用 inputs 批量协议
        {"inputs": pairs, "max_length": max_length},
    ]
    # TEI /rerank 只支持单 query：仅当本批次 query 完全一致时才能一次请求覆盖
    if len(set(queries)) == 1:
        variants.insert(0, {"query": queries[0], "texts": docs, "truncate": True})

    last_reason = "unknown"
    for index, payload in enumerate(variants):
        data, reason = _post_json(url, payload)
        if data is None:
            last_reason = reason
            if reason in ("http_4xx", "bad_json"):
                continue
            return None
        scores = _extract_scores(data, len(pairs))
        if scores is None:
            logger.warning(f"[Reranker] 远程响应分数解析失败（请求体变体#{index + 1}），尝试下一格式")
            last_reason = "bad_scores"
            continue
        return scores

    logger.error(f"[Reranker] 远程精排服务全部请求格式均失败，最后原因：{last_reason}")
    return None


def _remote_score_pairs(pairs: list, max_length: int) -> Optional[list]:
    """
    调用独立精排服务给 pairs 打分（自动分批）。
    :return: list[float]；任一批次失败返回 None（由调用方降级）
    """
    url = (reranker_config.remote_url or "").strip()
    if not url:
        logger.error("[Reranker] mode=remote 但 RERANKER_REMOTE_URL 未配置，无法调用远程精排服务")
        return None

    batch_size = _REMOTE_BATCH_SIZE if _REMOTE_BATCH_SIZE > 0 else 32
    all_scores = []
    for start in range(0, len(pairs), batch_size):
        batch = pairs[start:start + batch_size]
        batch_scores = _remote_score_batch(batch, max_length)
        if batch_scores is None:
            logger.error(
                f"[Reranker] 远程精排失败（第{start // batch_size + 1}批，共{len(batch)}条），终止本次远程调用"
            )
            return None
        all_scores.extend(batch_scores)

    if len(all_scores) != len(pairs):
        logger.error(f"[Reranker] 远程分数数量({len(all_scores)})与 pairs 数量({len(pairs)})不一致")
        return None
    return all_scores


# ==========================
# 本地模型
# ==========================
def get_reranker_model():
    """
    获取本地 FlagReranker 单例（local 模式）。
    延迟导入：remote 部署无需在业务进程加载 torch/transformers。
    """
    global _reranker_model
    if _reranker_model is None:
        try:
            from FlagEmbedding import FlagReranker
        except Exception as e:
            logger.error(f"[Reranker] 本地精排依赖（FlagEmbedding）不可用：{str(e)}")
            raise RuntimeError(
                "本地 Reranker 依赖不可用，请安装 FlagEmbedding 或改用 RERANKER_MODE=remote"
            ) from e
        _reranker_model = FlagReranker(
            model_name_or_path=reranker_config.bge_reranker_large,
            device=reranker_config.bge_reranker_device,
            use_fp16=reranker_config.bge_reranker_fp16
        )
    return _reranker_model


def compute_token_number(content: str) -> int:
    """
    计算字符串对应的 token 数量（用于精排前的上下文预算控制）。
    :param content: 待计算文本
    :return: token 数量；分词器不可用（remote 模式/依赖缺失）时降级为保守字符数估算并告警
    """
    if not content:
        return 0
    try:
        reranker_model = get_reranker_model()
        tokenizer = reranker_model.tokenizer
        token_list = tokenizer.encode(content, add_special_tokens=False)
        return len(token_list)
    except Exception as e:
        # 精排前的长度预算是「软约束」，此处降级不应打断主问答链路
        # 中文场景 1 字符 ≈ 1~1.3 token，取字符数作保守上界，宁可多压缩也不超模型长度
        logger.warning(f"[Reranker] tokenizer 不可用，token 数降级为字符数估算：{str(e)}")
        return len(content)


# ==========================
# 统一安全打分入口
# ==========================
def _local_compute_score(pairs: list) -> Optional[list]:
    """本地 FlagReranker 打分，兼容单结果标量返回"""
    model = get_reranker_model()
    try:
        raw = model.compute_score(pairs, normalize=True)
    except TypeError:
        # 个别 FlagEmbedding 版本不支持 normalize 参数
        raw = model.compute_score(pairs)

    # 关键兼容点：单条 pair 时 FlagReranker 返回标量 float，而非 list
    if isinstance(raw, (int, float)):
        return [float(raw)]
    if isinstance(raw, (list, tuple)):
        try:
            return [float(x) for x in raw]
        except (TypeError, ValueError):
            return None
    return None


def score_pairs_safely(pairs: list, max_length: int = 2048) -> list:
    """
    安全打分入口：空输入返回 []，异常绝不外抛，返回与输入等长的分数列表。

    :param pairs: [[query, doc], ...] 查询-文档对
    :param max_length: 单对最大 token 长度（远程服务透传，本地模型由自身配置决定）
    :return: list[float]，与 pairs 顺序一一对应；完全不可用时返回中性 0.0 列表（保持原顺序）
    """
    # 1. 空输入快速返回
    if not pairs:
        return []
    if not isinstance(pairs, (list, tuple)):
        logger.error(f"[Reranker] pairs 入参类型非法：{type(pairs)}，返回空分数列表")
        return []

    # 2. 入参清洗：只保留合法的 [query, doc] 字符串对，非法项用空串占位保持长度对齐
    normalized_pairs = []
    for pair in pairs:
        if isinstance(pair, (list, tuple)) and len(pair) >= 2:
            query = pair[0] if isinstance(pair[0], str) else str(pair[0] or "")
            doc = pair[1] if isinstance(pair[1], str) else str(pair[1] or "")
            normalized_pairs.append([query, doc])
        else:
            logger.warning(f"[Reranker] 跳过非法 pair：{pair!r}")
            normalized_pairs.append(["", ""])

    mode = (reranker_config.mode or "local").strip().lower()
    safe_max_length = max_length if isinstance(max_length, int) and max_length > 0 else 2048

    # 3. remote 优先
    if mode == "remote":
        try:
            remote_scores = _remote_score_pairs(normalized_pairs, safe_max_length)
        except Exception as e:
            logger.error(f"[Reranker] 远程精排调用异常，降级本地模型：{str(e)}", exc_info=True)
            remote_scores = None
        if remote_scores is not None:
            return remote_scores
        logger.warning("[Reranker] 远程精排服务不可用，降级使用本地 FlagReranker")

    # 4. 本地精排
    try:
        local_scores = _local_compute_score(normalized_pairs)
    except Exception as e:
        logger.error(f"[Reranker] 本地精排失败，返回中性分数：{str(e)}", exc_info=True)
        local_scores = None

    if local_scores is not None and len(local_scores) == len(normalized_pairs):
        return local_scores

    # 5. 全通道失败：返回中性 0.0，保持输入顺序，绝不中断主问答链路
    logger.error(
        f"[Reranker] 精排全部通道不可用，返回 {len(normalized_pairs)} 个中性分数（保持原顺序）"
    )
    return [0.0] * len(normalized_pairs)


if __name__ == '__main__':
    str1 = "RRF是一种倒数排名融合算法"
    print(compute_token_number(str1))
