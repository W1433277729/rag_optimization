"""
离线知识图谱入库节点（node_import_kg）

职责：
1. 复用 milvus_config.entity_name_collection（知识图谱实体/三元组集合）；
2. 调用大模型按 kg_triple_extract.prompt 抽取 4 类高价值三元组；
3. 为每条三元组生成 BGE-M3 稠密 + 稀疏双路向量后写入 Milvus；
4. 采用「先写新版本 → 再删旧版本」的无空窗切换，避免检索空窗；
5. 单块/单条异常一律跳过并记录日志，绝不阻塞主流程。

安全约束：
- 租户隔离与 ACL 过滤统一由 utils/clients/milvus_expr_builder.build_milvus_filter 构建；
- file_title / doc_version 等动态值统一经 utils.escape_milvus_string_utils.escape_milvus_string 转义；
- 连接失败 / 集合缺失 / Schema 不兼容时降级为日志 + 安全返回，不抛异常中断导入链路。
"""

import json
import uuid

from langchain_core.messages import HumanMessage
from langchain_core.output_parsers import StrOutputParser
from pymilvus import DataType

from common.config.milvus_config import milvus_config
from common.logging.logger import logger, node_log, step_log
from processor.import_processor.state import ImportGraphState
from utils.clients.milvus_expr_builder import build_milvus_filter
from utils.clients.milvus_utils import get_milvus_client
from utils.escape_milvus_string_utils import escape_milvus_string
from utils.lm.embedding_utils import generate_embeddings
from utils.lm.lm_utils import get_llm_client
from utils.load_prompt import load_prompt
from utils.task_utils import add_done_task, add_running_task

# ===================== 图谱入库常量 =====================
# 单块送入大模型的最大字符数，防止超长切片拖垮抽取链路
KG_CHUNK_TEXT_MAX_CHARS = 4000
# 单个切片最多保留的三元组数量，防止异常输出导致写入量爆炸
KG_MAX_TRIPLES_PER_CHUNK = 16
# 向量化批大小（与 BGE-M3 编码批次保持一致）
KG_EMBED_BATCH_SIZE = 16
# 允许的关系类型（与 kg_triple_extract.prompt 严格一致）
KG_ALLOWED_RELATIONS = ("导致故障", "排查步骤", "适用配件/耗材", "参数对比/依赖")

# 集合字段长度上限（Milvus VARCHAR max_length 按字节计）
_KG_HEAD_MAX = 512
_KG_RELATION_MAX = 128
_KG_TAIL_MAX = 1024
_KG_EVIDENCE_MAX = 2048
_KG_CONTENT_MAX = 8192
_KG_ITEM_NAME_MAX = 512
_KG_FILE_TITLE_MAX = 1024
_KG_TENANT_MAX = 256
_KG_DOC_VERSION_MAX = 128
_KG_ROLE_ELEMENT_MAX = 256
_KG_ROLE_MAX_CAPACITY = 32

# 存量集合必须具备的企业级字段，缺失时给出迁移提示并安全跳过
KG_REQUIRED_FIELDS = {
    "head",
    "relation",
    "tail",
    "evidence",
    "content",
    "item_name",
    "file_title",
    "tenant_id",
    "access_roles",
    "doc_version",
    "is_active",
    "dense_vector",
    "sparse_vector",
}


def _clip(value, max_bytes: int) -> str:
    """按 UTF-8 字节数安全截断字符串，避免超出 Milvus VARCHAR 长度上限。"""
    text = "" if value is None else str(value)
    raw = text.encode("utf-8")
    if len(raw) <= max_bytes:
        return text
    return raw[:max_bytes].decode("utf-8", errors="ignore")


def _quote_literal(value) -> str:
    """动态过滤值统一转义并加双引号，禁止直接拼接用户输入。"""
    return f'"{escape_milvus_string(value)}"'


def _normalize_access_roles(access_roles) -> list:
    """归一化角色白名单：兼容 None/字符串/可迭代对象，并强制包含 public。"""
    if access_roles is None:
        roles = []
    elif isinstance(access_roles, str):
        roles = [x.strip() for x in access_roles.split(",")]
    else:
        try:
            roles = [str(x).strip() for x in access_roles]
        except TypeError:
            roles = []
    cleaned = {r for r in roles if r}
    cleaned.add("public")
    return sorted(cleaned)


def _extract_json_object(text):
    """从大模型输出中稳健提取 JSON 对象，兼容 ```json 代码块与前后噪声。"""
    if not text:
        return None
    cleaned = str(text).strip()
    if cleaned.startswith("```"):
        # 去掉首行 ``` 或 ```json 以及结尾的 ```
        first_newline = cleaned.find("\n")
        cleaned = cleaned[first_newline + 1:] if first_newline != -1 else cleaned
        if cleaned.rstrip().endswith("```"):
            cleaned = cleaned.rstrip()[:-3]
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start == -1 or end <= start:
        return None
    try:
        parsed = json.loads(cleaned[start:end + 1])
        return parsed if isinstance(parsed, dict) else None
    except Exception:
        logger.warning("大模型三元组输出不是合法 JSON，已跳过该切片")
        return None


def _normalize_relation(relation: str) -> str:
    """把模型可能输出的近义关系名收敛到 4 类标准关系；无法收敛返回空串。"""
    relation = (relation or "").strip()
    if relation in KG_ALLOWED_RELATIONS:
        return relation
    if ("排查" in relation) or ("步骤" in relation) or ("方法" in relation):
        return "排查步骤"
    if ("配件" in relation) or ("耗材" in relation):
        return "适用配件/耗材"
    if ("参数" in relation) or ("依赖" in relation) or ("对比" in relation):
        return "参数对比/依赖"
    if ("故障" in relation) or ("原因" in relation) or ("导致" in relation):
        return "导致故障"
    return ""


def _normalize_triples(raw_json, seen: set) -> list:
    """
    校验并归一化三元组：
    - 必须有 head/relation/tail；
    - relation 收敛到 4 类标准关系；
    - 按 (head, relation, tail) 全局去重；
    - 单切片数量封顶。
    """
    if not isinstance(raw_json, dict):
        return []
    items = raw_json.get("triples")
    if not isinstance(items, list):
        return []

    triples = []
    for item in items:
        if len(triples) >= KG_MAX_TRIPLES_PER_CHUNK:
            break
        if not isinstance(item, dict):
            continue
        head = str(item.get("head") or "").strip()
        tail = str(item.get("tail") or "").strip()
        relation = _normalize_relation(str(item.get("relation") or ""))
        evidence = str(item.get("evidence") or "").strip()
        if not head or not tail or not relation:
            continue
        key = (head, relation, tail)
        if key in seen:
            continue
        seen.add(key)
        triples.append(
            {
                "head": head,
                "relation": relation,
                "tail": tail,
                "evidence": evidence,
            }
        )
    return triples


def _build_kg_content(head: str, relation: str, tail: str, evidence: str,
                      item_name: str, file_title: str) -> str:
    """把三元组拼成可直接向量化、也可直接展示的图谱文档文本。"""
    parts = [
        f"【主体】{head}",
        f"【关系】{relation}",
        f"【客体】{tail}",
    ]
    if evidence:
        parts.append(f"【依据】{evidence}")
    parts.append(f"【商品】{item_name}")
    parts.append(f"【文档】{file_title}")
    return "\n".join(parts)


def _build_version_switch_expr(tenant_id, access_roles, file_title, doc_version) -> str:
    """
    构建「删除旧版本」过滤表达式。
    租户 + ACL 基线强制复用 build_milvus_filter（only_active=False，旧版本可能已软删）；
    file_title / doc_version 经 escape_milvus_string 转义后再补充，杜绝表达式注入。
    """
    base_expr = build_milvus_filter(
        tenant_id=tenant_id,
        user_roles=access_roles,
        only_active=False,
    )
    return (
        f"{base_expr}"
        f" and file_title == {_quote_literal(file_title)}"
        f" and doc_version != {_quote_literal(doc_version)}"
    )


@step_log("step_1_validate_and_get_data")
def step_1_validate_and_get_data(state):
    """
    校验并收集图谱入库所需上下文。
    返回 dict；任一关键信息缺失时返回 None（由节点安全降级，不抛异常）。
    """
    chunks = state.get("chunks") or state.get("embeddings_content") or []
    if not isinstance(chunks, list):
        logger.error("图谱入库：chunks 类型非法，已跳过")
        return None
    if not chunks:
        logger.warning("图谱入库：chunks 为空，无内容可抽取，已跳过")
        return None

    file_title = str(state.get("file_title") or "").strip()
    if not file_title:
        logger.warning("图谱入库：file_title 为空，无法做版本切换定位，已跳过")
        return None

    item_name = str(state.get("item_name") or "").strip()
    if not item_name:
        item_name = str(chunks[0].get("item_name") or "").strip() or file_title
        logger.warning(f"图谱入库：item_name 缺失，回落到 {item_name}")

    tenant_id = str(state.get("tenant_id") or "default").strip() or "default"
    access_roles = _normalize_access_roles(state.get("access_roles"))

    doc_version = str(state.get("doc_version") or "").strip()
    if not doc_version:
        doc_version = uuid.uuid4().hex[:12]
        logger.warning(f"图谱入库：doc_version 缺失，生成临时版本号 {doc_version}")

    return {
        "chunks": chunks,
        "file_title": file_title,
        "item_name": item_name,
        "tenant_id": tenant_id,
        "access_roles": access_roles,
        "doc_version": doc_version,
    }


@step_log("step_2_prepared_kg_collection")
def step_2_prepared_kg_collection():
    """
    准备知识图谱集合：
    - 不存在则按企业级 Schema 创建（含 tenant_id/access_roles/doc_version/is_active 与双路向量）；
    - 已存在则校验必备字段，缺失时打印迁移提示并返回 False（不写入、不崩溃）。
    """
    collection_name = getattr(milvus_config, "entity_name_collection", None)
    if not collection_name:
        logger.error("图谱入库：未配置 ENTITY_NAME_COLLECTION，已跳过")
        return False

    milvus_client = get_milvus_client()
    if milvus_client is None:
        logger.error("图谱入库：Milvus 客户端不可用，已降级跳过")
        return False

    try:
        if milvus_client.has_collection(collection_name=collection_name):
            try:
                desc = milvus_client.describe_collection(collection_name=collection_name)
                fields = {f.get("name") for f in (desc or {}).get("fields", []) if isinstance(f, dict)}
            except Exception as e:
                logger.error(f"图谱入库：读取集合 {collection_name} Schema 失败，已跳过：{e}")
                return False

            missing = KG_REQUIRED_FIELDS - fields
            if missing:
                logger.error(
                    f"图谱集合 {collection_name} 缺少企业级字段 {sorted(missing)}，"
                    f"为避免写入错乱已跳过知识图谱入库。请迁移集合，"
                    f"或在 .env 中配置 ENTITY_NAME_COLLECTION=kb_graph_entity_names_v2 后重启。"
                )
                return False
            logger.info(f"图谱集合 {collection_name} 已存在且 Schema 兼容，直接复用")
            return True

        logger.info(f"图谱集合 {collection_name} 不存在，开始创建企业级 Schema")
        schema = milvus_client.create_schema(
            auto_id=True,
            enable_dynamic_field=True,
        )
        schema.add_field(field_name="pk", datatype=DataType.INT64, is_primary=True)
        schema.add_field(field_name="head", datatype=DataType.VARCHAR, max_length=_KG_HEAD_MAX)
        schema.add_field(field_name="relation", datatype=DataType.VARCHAR, max_length=_KG_RELATION_MAX)
        schema.add_field(field_name="tail", datatype=DataType.VARCHAR, max_length=_KG_TAIL_MAX)
        schema.add_field(field_name="evidence", datatype=DataType.VARCHAR, max_length=_KG_EVIDENCE_MAX)
        schema.add_field(field_name="content", datatype=DataType.VARCHAR, max_length=_KG_CONTENT_MAX)
        schema.add_field(field_name="item_name", datatype=DataType.VARCHAR, max_length=_KG_ITEM_NAME_MAX)
        schema.add_field(field_name="file_title", datatype=DataType.VARCHAR, max_length=_KG_FILE_TITLE_MAX)
        schema.add_field(field_name="tenant_id", datatype=DataType.VARCHAR, max_length=_KG_TENANT_MAX)
        schema.add_field(
            field_name="access_roles",
            datatype=DataType.ARRAY,
            element_type=DataType.VARCHAR,
            max_capacity=_KG_ROLE_MAX_CAPACITY,
            max_length=_KG_ROLE_ELEMENT_MAX,
        )
        schema.add_field(field_name="doc_version", datatype=DataType.VARCHAR, max_length=_KG_DOC_VERSION_MAX)
        schema.add_field(field_name="is_active", datatype=DataType.BOOL)
        schema.add_field(field_name="dense_vector", datatype=DataType.FLOAT_VECTOR, dim=1024)
        schema.add_field(field_name="sparse_vector", datatype=DataType.SPARSE_FLOAT_VECTOR)

        index_params = milvus_client.prepare_index_params()
        index_params.add_index(
            field_name="dense_vector",
            index_type="HNSW",
            index_name="dense_vector_index",
            metric_type="COSINE",
            params={"M": 64, "efConstruction": 100},
        )
        index_params.add_index(
            field_name="sparse_vector",
            index_type="SPARSE_INVERTED_INDEX",
            index_name="sparse_vector_index",
            metric_type="IP",
            params={"inverted_index_algo": "DAAT_MAXSCORE"},
        )
        milvus_client.create_collection(
            collection_name=collection_name,
            schema=schema,
            index_params=index_params,
        )
        logger.info(f"图谱集合 {collection_name} 创建成功")
        return True
    except Exception as e:
        logger.error(f"图谱入库：准备集合 {collection_name} 失败，已降级跳过：{e}", exc_info=True)
        return False


@step_log("step_3_extract_triples_from_chunks")
def step_3_extract_triples_from_chunks(chunks, item_name, file_title):
    """
    逐切片调用大模型抽取三元组。
    任一切片失败仅记录日志并跳过，不影响其他切片。
    """
    try:
        llm = get_llm_client(json_mode=True)
        chain = llm | StrOutputParser()
    except Exception as e:
        logger.error(f"图谱入库：LLM 客户端初始化失败，已跳过三元组抽取：{e}")
        return []

    all_triples = []
    seen = set()
    for index, chunk in enumerate(chunks):
        if not isinstance(chunk, dict):
            continue
        chunk_text = str(chunk.get("content") or chunk.get("text") or "").strip()
        if not chunk_text:
            continue
        chunk_text = chunk_text[:KG_CHUNK_TEXT_MAX_CHARS]
        try:
            prompt_text = load_prompt(
                "kg_triple_extract",
                item_name=item_name,
                file_title=file_title,
                chunk_text=chunk_text,
            )
            message = HumanMessage(content=prompt_text)
            raw_output = chain.invoke([message])
            raw_json = _extract_json_object(raw_output)
            triples = _normalize_triples(raw_json, seen)
            all_triples.extend(triples)
            logger.debug(f"图谱入库：第 {index + 1}/{len(chunks)} 个切片抽取到 {len(triples)} 条三元组")
        except Exception as e:
            logger.warning(f"图谱入库：第 {index + 1}/{len(chunks)} 个切片处理失败，已跳过：{e}")
            continue

    logger.info(f"图谱入库：三元组抽取完成，共得到 {len(all_triples)} 条有效三元组")
    return all_triples


def _vectorize_rows(rows: list) -> list:
    """为三元组文本批量生成双路向量；整批失败时逐条重试，单条失败跳过。"""
    if not rows:
        return []

    def _fill(row, dense, sparse):
        item = dict(row)
        item["dense_vector"] = dense
        item["sparse_vector"] = sparse
        return item

    results = []
    for start in range(0, len(rows), KG_EMBED_BATCH_SIZE):
        batch = rows[start:start + KG_EMBED_BATCH_SIZE]
        texts = [r["_kg_text"] for r in batch]
        try:
            embedding_result = generate_embeddings(texts)
            dense_list = embedding_result.get("dense") or []
            sparse_list = embedding_result.get("sparse") or []
            if len(dense_list) != len(batch) or len(sparse_list) != len(batch):
                raise ValueError("向量数量与文本数量不一致")
            for row, dense, sparse in zip(batch, dense_list, sparse_list):
                results.append(_fill(row, dense, sparse))
        except Exception as e:
            logger.warning(f"图谱入库：批量向量化失败，回退逐条处理：{e}")
            for row in batch:
                try:
                    embedding_result = generate_embeddings([row["_kg_text"]])
                    dense_list = embedding_result.get("dense") or []
                    sparse_list = embedding_result.get("sparse") or []
                    if not dense_list or not sparse_list:
                        raise ValueError("单条向量为空")
                    results.append(_fill(row, dense_list[0], sparse_list[0]))
                except Exception as single_error:
                    logger.warning(f"图谱入库：单条三元组向量化失败，已跳过：{single_error}")
    return results


@step_log("step_4_vectorize_kg_rows")
def step_4_vectorize_kg_rows(triples, ctx):
    """把三元组转换为可直接写入 Milvus 的行数据（含向量与 ACL/版本字段）。"""
    rows = []
    for triple in triples:
        head = _clip(triple.get("head"), _KG_HEAD_MAX)
        relation = _clip(triple.get("relation"), _KG_RELATION_MAX)
        tail = _clip(triple.get("tail"), _KG_TAIL_MAX)
        evidence = _clip(triple.get("evidence"), _KG_EVIDENCE_MAX)
        kg_text = _build_kg_content(
            head, relation, tail, evidence, ctx["item_name"], ctx["file_title"]
        )
        rows.append(
            {
                "head": head,
                "relation": relation,
                "tail": tail,
                "evidence": evidence,
                "content": _clip(kg_text, _KG_CONTENT_MAX),
                "item_name": _clip(ctx["item_name"], _KG_ITEM_NAME_MAX),
                "file_title": _clip(ctx["file_title"], _KG_FILE_TITLE_MAX),
                "tenant_id": _clip(ctx["tenant_id"], _KG_TENANT_MAX),
                "access_roles": [
                    _clip(role, _KG_ROLE_ELEMENT_MAX) for role in ctx["access_roles"]
                ][:_KG_ROLE_MAX_CAPACITY],
                "doc_version": _clip(ctx["doc_version"], _KG_DOC_VERSION_MAX),
                "is_active": True,
                "_kg_text": kg_text,
            }
        )

    vectorized = _vectorize_rows(rows)
    # 去掉仅用于向量化的内部字段
    for row in vectorized:
        row.pop("_kg_text", None)
    logger.info(f"图谱入库：向量化完成，可写入行数 {len(vectorized)}/{len(rows)}")
    return vectorized


@step_log("step_5_insert_and_switch_version")
def step_5_insert_and_switch_version(rows, tenant_id, access_roles, file_title, doc_version):
    """
    无空窗版本切换：
    1. 先写入新版本（is_active=True）并 flush；
    2. 写入成功后再删除同租户、同文档的旧版本；
    3. 任一步失败均不抛异常，避免阻塞主流程。
    """
    collection_name = getattr(milvus_config, "entity_name_collection", None)
    if not collection_name or not rows:
        return 0

    milvus_client = get_milvus_client()
    if milvus_client is None:
        logger.error("图谱入库：Milvus 客户端不可用，写入已跳过")
        return 0

    try:
        milvus_client.insert(collection_name=collection_name, data=rows)
        try:
            milvus_client.flush(collection_name=collection_name)
        except Exception as flush_error:
            logger.warning(f"图谱入库：flush 失败（不影响已写入数据）：{flush_error}")
        logger.info(f"图谱入库：新版本 {doc_version} 已写入 {len(rows)} 条三元组")
    except Exception as e:
        logger.error(f"图谱入库：新版本写入失败，已保留旧版本数据并跳过清理：{e}", exc_info=True)
        return 0

    # 仅在新版本写入成功后清理旧版本，确保切换过程无检索空窗
    try:
        expr = _build_version_switch_expr(tenant_id, access_roles, file_title, doc_version)
        milvus_client.delete(collection_name=collection_name, filter=expr)
        logger.info(f"图谱入库：旧版本数据清理完成，doc_version != {doc_version}")
    except Exception as e:
        logger.warning(f"图谱入库：旧版本清理失败（新版本仍可用）：{e}")

    return len(rows)


@node_log("node_import_kg")
def node_import_kg(state: ImportGraphState) -> ImportGraphState:
    """
    节点：离线知识图谱入库（node_import_kg）
    在 node_import_milvus 之后执行，失败时只记录日志并返回原 state，绝不阻塞主流程。
    """
    try:
        add_running_task(state.get("task_id"), "node_import_kg")
    except Exception as e:
        logger.warning(f"图谱入库：任务状态登记失败（不影响主流程）：{e}")

    try:
        ctx = step_1_validate_and_get_data(state)
        if ctx is None:
            return state

        if not step_2_prepared_kg_collection():
            return state

        triples = step_3_extract_triples_from_chunks(
            ctx["chunks"], ctx["item_name"], ctx["file_title"]
        )
        if not triples:
            logger.info("图谱入库：未抽取到有效三元组，跳过写入")
            return state

        rows = step_4_vectorize_kg_rows(triples, ctx)
        if not rows:
            logger.info("图谱入库：没有成功向量化的三元组，跳过写入")
            return state

        inserted = step_5_insert_and_switch_version(
            rows,
            ctx["tenant_id"],
            ctx["access_roles"],
            ctx["file_title"],
            ctx["doc_version"],
        )
        logger.info(
            f"图谱入库完成：file_title={ctx['file_title']}，"
            f"doc_version={ctx['doc_version']}，写入 {inserted} 条三元组"
        )
    except Exception as e:
        # 图谱属增强通道，任何异常均降级为日志，绝不中断文档入库主流程
        logger.error(f"图谱入库节点异常，已降级跳过，不影响主流程：{e}", exc_info=True)
    finally:
        try:
            add_done_task(state.get("task_id"), "node_import_kg")
        except Exception as e:
            logger.warning(f"图谱入库：任务完成状态登记失败（不影响主流程）：{e}")

    return state
