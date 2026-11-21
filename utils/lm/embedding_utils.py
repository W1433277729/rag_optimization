"""
BGE-M3 混合向量（稠密 + 稀疏）客户端。

设计目标（企业生产级）：
1. 双模式：`embedding_config.mode == "remote"` 走独立推理服务（兼容 TEI / Xinference /
   自建 BGE-M3 聚合 HTTP API），`local` 模式保留本地模型单例；
2. 对外契约不变：`generate_embeddings(texts) -> {"dense": [...], "sparse": [...]}`；
3. 远程调用使用全局 `requests.Session()` 连接池，超时/重试可控；
4. 远程服务异常时**不抛 ValueError 打断主链路**：先尝试降级本地模型，
   本地也不可用时抛出带清晰上下文的 RuntimeError（由调用方决定重试/降级）。
"""
import os
from typing import Any, Optional

from common.logging.logger import logger
from common.config.embedding_config import embedding_config

# -------------------------- 远程推理服务参数（可通过 .env 覆盖） --------------------------
_REMOTE_CONNECT_TIMEOUT = float(os.getenv("EMBEDDING_REMOTE_CONNECT_TIMEOUT") or "3")
_REMOTE_READ_TIMEOUT = float(os.getenv("EMBEDDING_REMOTE_READ_TIMEOUT") or "30")
_REMOTE_BATCH_SIZE = int(os.getenv("EMBEDDING_REMOTE_BATCH_SIZE") or "16")

# 模型单例对象，避免重复初始化（local 模式）
_bge_m3_ef = None
# 全局 HTTP 连接池单例（remote 模式），避免每次请求重建 TCP 连接
_http_session = None


# ==========================
# 连接池与请求基础能力
# ==========================
def _get_http_session():
    """
    获取全局 requests.Session 连接池单例。
    依赖缺失/初始化失败时返回 None（调用方降级），绝不在 import/构造期抛异常。
    """
    global _http_session
    if _http_session is not None:
        return _http_session
    try:
        import requests
        from requests.adapters import HTTPAdapter

        session = requests.Session()
        # 连接池放大，适配批量入库时的高并发；重试由 _post_json 自己控制，避免双重重试
        adapter = HTTPAdapter(pool_connections=8, pool_maxsize=32, max_retries=0)
        session.mount("http://", adapter)
        session.mount("https://", adapter)
        _http_session = session
        logger.debug("[Embedding] 远程推理 HTTP 连接池初始化完成")
        return _http_session
    except Exception as e:  # 依赖缺失/环境异常：只降级，不阻断进程
        logger.error(f"[Embedding] 初始化HTTP连接池失败，将降级本地模型：{str(e)}")
        return None


def _build_headers() -> dict:
    """构造远程服务请求头，配置了 api_key 才注入 Bearer 鉴权"""
    headers = {"Content-Type": "application/json"}
    api_key = (embedding_config.remote_api_key or "").strip()
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    return headers


def _post_json(url: str, payload: dict) -> tuple[Optional[Any], str]:
    """
    向远程推理服务发送一次 POST 请求。
    :return: (解析后的 JSON 或 None, 失败原因/状态标记)
             失败原因以 "http_4xx" / "http_5xx" / "network" / "no_session" / "bad_json" 标注，
             用于上层决定「换请求体格式重试」还是「直接降级」。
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
    except Exception as e:  # 连接失败/超时/连接被重置
        logger.error(f"[Embedding] 远程推理服务请求异常：{url} -> {str(e)}")
        return None, "network"

    if resp.status_code >= 400:
        # 4xx 通常是请求体契约不一致（TEI / Xinference / 自建 API 字段差异），允许换格式重试
        level = "http_4xx" if resp.status_code < 500 else "http_5xx"
        logger.warning(
            f"[Embedding] 远程推理服务返回异常状态：{resp.status_code}（{level}），"
            f"响应片段：{(resp.text or '')[:200]}"
        )
        return None, level

    try:
        return resp.json(), "ok"
    except Exception as e:
        logger.error(f"[Embedding] 远程推理服务响应不是合法JSON：{str(e)}")
        return None, "bad_json"


# ==========================
# 远程响应解析（多协议兼容）
# ==========================
def _to_float_vector(vec: Any) -> Optional[list]:
    """将任意候选向量转为 Python float 列表；非法/空向量返回 None"""
    if not isinstance(vec, (list, tuple)) or len(vec) == 0:
        return None
    try:
        return [float(x) for x in vec]
    except (TypeError, ValueError):
        return None


def _extract_dense(payload: Any, expected: int) -> Optional[list]:
    """
    从不同协议响应中提取稠密向量，统一为 list[list[float]]：
    - 自建聚合 API:  {"dense": [[...]], "sparse": [...]}
    - TEI:           [[...], [...]] 或 {"embeddings": [[...]]}
    - OpenAI/Xinference 兼容: {"data": [{"embedding": [...]}]}
    """
    dense_raw = None
    if isinstance(payload, dict):
        if isinstance(payload.get("dense"), (list, tuple)):
            dense_raw = payload["dense"]
        elif isinstance(payload.get("embeddings"), (list, tuple)):
            dense_raw = payload["embeddings"]
        elif isinstance(payload.get("data"), (list, tuple)):
            dense_raw = [
                item.get("embedding") if isinstance(item, dict) else item
                for item in payload["data"]
            ]
    elif isinstance(payload, (list, tuple)):
        # 单条文本时部分服务直接返回一维向量
        if payload and all(isinstance(x, (int, float)) for x in payload):
            dense_raw = [payload]
        else:
            dense_raw = list(payload)

    if not isinstance(dense_raw, (list, tuple)) or len(dense_raw) != expected:
        return None

    dense = []
    for vec in dense_raw:
        parsed = _to_float_vector(vec)
        if parsed is None:
            return None
        dense.append(parsed)
    return dense


def _normalize_sparse_item(item: Any) -> dict:
    """把单条稀疏向量归一化为 {int_index: float_weight}，无法解析时返回空字典"""
    # 已是 {index: weight} 字典
    if isinstance(item, dict):
        # {"indices": [...], "values": [...]} 形式
        if isinstance(item.get("indices"), (list, tuple)) and isinstance(item.get("values"), (list, tuple)):
            try:
                return {int(k): float(v) for k, v in zip(item["indices"], item["values"])}
            except (TypeError, ValueError):
                return {}
        # {"index": i, "value": v} 形式
        if "index" in item and "value" in item:
            try:
                return {int(item["index"]): float(item["value"])}
            except (TypeError, ValueError):
                return {}
        # 标准 dict 形式
        try:
            return {int(k): float(v) for k, v in item.items()}
        except (TypeError, ValueError):
            return {}
    # [[index, weight], ...] 形式
    if isinstance(item, (list, tuple)):
        try:
            return {int(pair[0]): float(pair[1]) for pair in item if len(pair) >= 2}
        except (TypeError, ValueError, IndexError):
            return {}
    return {}


def _extract_sparse(payload: Any, expected: int) -> list:
    """
    提取稀疏向量，统一为 list[dict[int, float]]。
    远程服务（典型 TEI 纯稠密协议）不返回稀疏向量时降级为 [{}...]，
    只丢稀疏召回通道，不阻塞稠密向量链路。
    """
    if isinstance(payload, dict):
        sparse_raw = payload.get("sparse")
        if sparse_raw is None:
            sparse_raw = payload.get("sparse_embeddings")
    else:
        sparse_raw = None

    if not isinstance(sparse_raw, (list, tuple)) or len(sparse_raw) != expected:
        if sparse_raw is not None:
            logger.warning("[Embedding] 远程服务返回的稀疏向量数量/格式不符，稀疏通道降级为空")
        else:
            logger.warning("[Embedding] 远程服务未返回稀疏向量，稀疏召回通道降级（仅使用稠密向量）")
        return [{} for _ in range(expected)]

    return [_normalize_sparse_item(item) for item in sparse_raw]


# ==========================
# 远程批量编码
# ==========================
def _remote_embed_batch(texts: list) -> Optional[dict]:
    """
    单批次远程编码。请求体按「聚合协议 → TEI → 通用」顺序尝试，
    仅在 4xx（契约不一致）时换下一个格式；5xx/网络异常直接判定失败，避免放大故障。
    """
    url = (embedding_config.remote_url or "").strip()
    payload_variants = [
        # 自建 BGE-M3 聚合 API：一次返回 dense + sparse
        {"inputs": texts, "texts": texts, "return_sparse": True, "normalize": True},
        # TEI / Xinference 原生：inputs 批量文本
        {"inputs": texts, "normalize": True},
        # 部分自建服务的字段约定
        {"texts": texts, "return_sparse": True},
        # 最小合法请求体
        {"inputs": texts},
    ]

    last_reason = "unknown"
    for index, payload in enumerate(payload_variants):
        data, reason = _post_json(url, payload)
        if data is None:
            last_reason = reason
            if reason in ("http_4xx", "bad_json"):
                # 请求体契约不一致或响应不可解析，尝试下一个格式
                continue
            return None
        dense = _extract_dense(data, len(texts))
        if dense is None:
            logger.warning(f"[Embedding] 远程响应稠密向量解析失败（请求体变体#{index + 1}），尝试下一格式")
            last_reason = "bad_dense"
            continue
        sparse = _extract_sparse(data, len(texts))
        return {"dense": dense, "sparse": sparse}

    logger.error(f"[Embedding] 远程推理服务全部请求格式均失败，最后原因：{last_reason}")
    return None


def _remote_generate_embeddings(texts: list) -> Optional[dict]:
    """
    调用独立推理服务生成混合向量（自动分批）。
    :return: {"dense": [...], "sparse": [...]}；任一批次失败返回 None（由调用方降级）
    """
    url = (embedding_config.remote_url or "").strip()
    if not url:
        logger.error("[Embedding] mode=remote 但 EMBEDDING_REMOTE_URL 未配置，无法调用远程推理服务")
        return None

    batch_size = _REMOTE_BATCH_SIZE if _REMOTE_BATCH_SIZE > 0 else 16
    all_dense, all_sparse = [], []
    for start in range(0, len(texts), batch_size):
        batch = texts[start:start + batch_size]
        batch_result = _remote_embed_batch(batch)
        if batch_result is None:
            logger.error(
                f"[Embedding] 远程批量编码失败（第{start // batch_size + 1}批，"
                f"共{len(batch)}条），终止本次远程调用"
            )
            return None
        all_dense.extend(batch_result["dense"])
        all_sparse.extend(batch_result["sparse"])

    if len(all_dense) != len(texts):
        logger.error(f"[Embedding] 远程稠密向量数量({len(all_dense)})与文本数量({len(texts)})不一致")
        return None
    return {"dense": all_dense, "sparse": all_sparse}


# ==========================
# 本地模型单例
# ==========================
def get_bge_m3_ef():
    """
    获取BGE-M3模型单例对象（local 模式），自动加载环境变量配置。
    注意：remote 模式不应调用本函数（避免无谓加载 torch 权重）。
    :return: 初始化完成的BGEM3EmbeddingFunction实例
    """
    global _bge_m3_ef
    # 单例模式：已初始化则直接返回，避免重复加载模型
    if _bge_m3_ef is not None:
        logger.debug("BGE-M3模型单例已存在，直接返回实例")
        return _bge_m3_ef

    # 延迟导入：remote 模式无需 pymilvus 模型依赖，避免 import 期强耦合
    try:
        from pymilvus.model.hybrid import BGEM3EmbeddingFunction
    except Exception as e:
        logger.error(f"[Embedding] 本地 BGE-M3 依赖（pymilvus.model）不可用：{str(e)}")
        raise RuntimeError(
            "本地 BGE-M3 依赖不可用，请安装 pymilvus[model] 或改用 EMBEDDING_MODE=remote"
        ) from e

    # 从环境变量加载配置，无配置则使用默认值
    # 本地有可以使用本地地址！ 没有使用 "BAAI/bge-m3" 会自动下载！ 如果云端部署也可以使用url地址！
    model_name = embedding_config.bge_m3_path or "BAAI/bge-m3"
    device = embedding_config.bge_device or "cpu"
    use_fp16 = embedding_config.bge_fp16 or False

    # 打印模型初始化配置，便于问题排查
    logger.info(
        "开始初始化BGE-M3模型",
        extra={
            "model_name": model_name,
            "device": device,
            "use_fp16": use_fp16,
            "normalize_embeddings": True
        }
    )

    try:
        # 初始化BGE-M3模型，开启原生L2归一化（适配Milvus IP内积检索）
        _bge_m3_ef = BGEM3EmbeddingFunction(
            model_name=model_name,
            device=device,
            use_fp16=use_fp16,
            normalize_embeddings=True  # 模型原生对稠密向量做L2归一化
        )
        logger.success("BGE-M3模型初始化成功，已开启原生L2归一化")
        return _bge_m3_ef
    except Exception as e:
        logger.error(f"BGE-M3模型初始化失败：{str(e)}", exc_info=True)
        raise  # 向上抛出异常，由调用方处理


# ==========================
# 本地编码
# ==========================
def _local_generate_embeddings(texts: list) -> dict:
    """本地模型编码（原逻辑保持不变，仅抽出以便与远程分支共享）"""
    # 加载BGE-M3模型单例
    model = get_bge_m3_ef()
    # 模型编码生成向量，返回dense（稠密向量）+sparse（CSR格式稀疏向量）
    embeddings = model.encode_documents(texts)
    logger.debug(f"模型编码完成，开始解析稀疏向量格式，共{len(texts)}条")

    # 初始化稀疏向量处理结果，解析为字典格式（适配序列化/存储）
    processed_sparse = []
    for i in range(len(texts)):
        # 提取第i个文本的稀疏向量索引：np.int64 → Python int（满足字典key可哈希要求）
        sparse_indices = embeddings["sparse"].indices[
            embeddings["sparse"].indptr[i]:embeddings["sparse"].indptr[i + 1]
        ].tolist()
        # 提取第i个文本的稀疏向量权重：np.float32 → Python float（适配JSON序列化/接口返回）
        sparse_data = embeddings["sparse"].data[
            embeddings["sparse"].indptr[i]:embeddings["sparse"].indptr[i + 1]
        ].tolist()
        # 构造{特征索引: 归一化权重}的稀疏向量字典
        sparse_dict = {k: v for k, v in zip(sparse_indices, sparse_data)}
        processed_sparse.append(sparse_dict)

    # 构造最终返回结果，稠密向量转列表（解决numpy数组不可序列化问题）
    return {
        "dense": [emb.tolist() for emb in embeddings["dense"]],  # 嵌套列表，与输入文本一一对应
        "sparse": processed_sparse  # 字典列表，模型已做L2归一化
    }


def generate_embeddings(texts):
    """
    为文本列表生成稠密+稀疏混合向量嵌入（归一化，适配 Milvus IP 检索）
    :param texts: 要生成嵌入的文本列表，单文本也需封装为列表
    :return: 字典格式的向量结果，key为dense/sparse，对应嵌套列表/字典列表
    :raise RuntimeError: remote 模式下远程服务不可用且本地降级也失败时抛出（非 ValueError，不误伤业务判断）
    """
    # 入参合法性校验（入参错误属于调用方 bug，保持原有快速失败语义）
    if not isinstance(texts, list) or len(texts) == 0:
        logger.warning("生成向量入参不合法，texts必须为非空列表")
        raise ValueError("参数texts必须是包含文本的非空列表")

    mode = (embedding_config.mode or "local").strip().lower()
    logger.info(f"开始为{len(texts)}条文本生成混合向量嵌入，推理模式：{mode}")

    if mode == "remote":
        try:
            remote_result = _remote_generate_embeddings(texts)
        except Exception as e:
            logger.error(f"[Embedding] 远程推理调用异常，降级本地模型：{str(e)}", exc_info=True)
            remote_result = None
        if remote_result is not None:
            logger.success(f"{len(texts)}条文本向量由远程推理服务生成完成")
            return remote_result
        logger.warning("[Embedding] 远程推理服务不可用，降级使用本地 BGE-M3 模型")

    try:
        result = _local_generate_embeddings(texts)
        logger.success(f"{len(texts)}条文本向量生成完成，格式已适配工业级使用")
        return result
    except Exception as e:
        logger.error(f"文本向量生成失败：{str(e)}", exc_info=True)
        if mode == "remote":
            # 远程 + 本地均失败：抛 RuntimeError 而非 ValueError，避免被业务层误判为参数错误
            raise RuntimeError(
                f"向量生成失败：远程推理服务({embedding_config.remote_url})与本地模型均不可用，原因：{str(e)}"
            ) from e
        raise  # local 模式保持原有语义，向上传递让调用方做重试/降级处理


"""
核心设计亮点&适配说明：
1. 双模式解耦：remote 模式通过全局 requests.Session 连接池访问 TEI/Xinference/自建 BGE-M3 服务，
   本地模型不再与业务进程强绑定；local 模式完全保持原行为；
2. 多协议兼容：请求体按「聚合协议 → TEI → 通用字段」顺序尝试，4xx 换格式、5xx/超时直接降级，
   避免把远程契约差异放大成整条链路的故障；
3. 稀疏通道可降级：远程服务只返回稠密向量时，稀疏向量置空并告警，仅丢失稀疏召回通道；
4. 防御式降级：远程不可用先回落本地模型，双重失败才抛 RuntimeError，绝不误用 ValueError；
5. 延迟导入：pymilvus.model 仅在 local 模式下导入，remote 部署无需携带重依赖；
6. 格式严格校验：dense/sparse 数量必须与输入条数一致，防止错位写库；
7. 模型原生归一化：local 模式开启 normalize_embeddings=True，单位化后 IP 等价余弦；
8. 彻底解决 NumPy 类型做 key 问题：sparse_indices 加 .tolist() 转 Python 原生 int;
9. 稀疏值适配序列化：sparse_data 加 .tolist()，支持 JSON 写入/接口返回/Milvus 入库；
10. 分级日志覆盖：远程请求、降级、失败原因全流程留痕，便于生产排障。
"""
