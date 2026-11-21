import json
import sys
import uuid
from pathlib import Path
from typing import List

from langchain_core.messages import HumanMessage
from langchain_core.output_parsers import StrOutputParser
from pymilvus import DataType

from common.config.milvus_config import milvus_config
from common.logging.logger import logger, node_log, step_log
from processor.import_processor.state import ImportGraphState
from utils.clients.milvus_utils import get_milvus_client
from utils.escape_milvus_string_utils import escape_milvus_string
from utils.lm.embedding_utils import generate_embeddings
from utils.lm.lm_utils import get_llm_client
from utils.load_prompt import load_prompt
from utils.task_utils import add_running_task, add_done_task

# 主体识别上下文切片数：取前 K 个切片用于 LLM 识别
ITEM_NAME_CONTEXT_CHUNK_K = 5
# 主体识别上下文总字符数上限：防止上下文过长导致大模型输入超限
ITEM_NAME_CONTEXT_TOTAL_MAX_CHARS = 2000

# 租户 / ACL 兜底基线：与 milvus_expr_builder、state 默认值保持一致
DEFAULT_TENANT = "default"
PUBLIC_ROLE = "public"
# 多租户 / ACL / 版本治理必备字段：存量集合缺失任一字段即视为旧版 Schema，必须显式拦截
GOVERNANCE_SCHEMA_FIELDS = ("parent_id", "tenant_id", "access_roles", "doc_version", "is_active")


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
    return sorted(cleaned)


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
    # 从状态中获取chunks
    chunks = state.get("chunks")
    # 从状态中获取file_title
    file_title = state.get("file_title")

    # 从状态中或者md_path
    md_path = state.get("md_path")
    # 如果从状态中没有找到chunks,尝试从本地读取
    md_path_obj = Path(md_path)
    if not chunks:
        if md_path_obj.is_file():
            # json_path_obj = md_path_obj.parent / f"{md_path_obj.stem}.json"
            # 只是在内存层面上创建新的Path对象，对磁盘文件没有影响
            json_path_obj:Path = md_path_obj.with_name(f"{md_path_obj.stem}.json")
            if json_path_obj.is_file():
                # 从json文件中读取chunks信息
                chunks = json.loads(json_path_obj.read_text(encoding="utf-8"))
                # 将chunks信息更新到状态中
                state["chunks"] = chunks
                logger.warning("从备份文件中读取chunks")
            else:
                logger.error(f"chunks没有值,同时也没有读取到对应json_path,抛出异常!")
                raise ValueError(f"chunks没有值,同时也没有读取到对应json_path,抛出异常!")
        else:
            logger.error(f"chunks没有值,同时也没有读取到对应md_path,抛出异常!")
            raise ValueError(f"chunks没有值,同时也没有读取到对应md_path,抛出异常!")

    if not file_title:
        file_title = md_path_obj.stem
        state["file_title"] = file_title
        logger.warning(f"file_title不存在,给与默认值:{file_title}")
    return chunks, file_title

@step_log("step_2_call_llm_return_item_name")
def step_2_call_llm_return_item_name(chunks, file_title):
    """
        调用大语言模型，提取商品名称
        chunk字典:
            里面原有属性:{"parent_title":"","content":"","part":"","title":"","file_title":""}
            需要的属性:{"parent_title":"","content":""}
            拼接提示词的时候: 标题：parent_title，内容：content\n
    """
    # 获取模型对象
    llm = get_llm_client()
    # 拼接提示词
    context = ""
    for chunk in chunks[:ITEM_NAME_CONTEXT_CHUNK_K]:
        context += f"标题：{chunk.get("parent_title")}，内容：{chunk.get("content")}\n"
    context = context[:ITEM_NAME_CONTEXT_TOTAL_MAX_CHARS]
    # 加载提示词模版
    prompt_text = load_prompt(name="item_name_recognition",file_title=file_title,context=context)
    message = HumanMessage(
        content=prompt_text
    )
    # 拼接调用链
    chains = llm | StrOutputParser()

    # 调用模型   获取提取到的商品名称
    item_name = chains.invoke([message])

    # 判断商品名是否提取成功   如果没有提取成功用文件名file_title替代
    if not item_name:
        item_name = file_title
        logger.warning(f"没有识别出item_name,使用file_title赋值:{item_name}")
    # 返回结果
    return item_name

@step_log("step_3_padding_item_name_to_chunks")
def step_3_padding_item_name_to_chunks(chunks, item_name):
    # 向chunk中填入item_name
    for chunk in chunks:
        chunk["item_name"] = item_name

@step_log("step_4_prepared_item_name_collection")
def step_4_prepared_item_name_collection():
    # 获取milvus客户端
    milvus_client = get_milvus_client()
    if milvus_client is None:
        logger.error("Milvus 客户端不可用，无法准备商品名称集合（请检查 MILVUS_URL 配置与 Milvus 服务状态）")
        raise RuntimeError("Milvus 客户端不可用，商品名称集合无法创建/校验，已中止入库（请检查 MILVUS_URL 与 Milvus 服务状态）")

    collection_name = milvus_config.item_name_collection
    # 判断集合是否存在
    has_collection = milvus_client.has_collection(collection_name=collection_name)
    # 如果存在，必须校验是否包含多租户治理字段，旧版集合直接拦截
    if has_collection:
        _assert_governance_schema(milvus_client, collection_name, "ITEM_NAME_COLLECTION", "kb_item_names_v2")
        logger.info(f"{collection_name}已经存在且包含多租户治理字段,可以直接使用!")
        return
    logger.info(f"{collection_name}不存在,进行集合的创建!")
    # 创建schema
    schema = milvus_client.create_schema(
        auto_id=True,  # 主键是否自增
        enable_dynamic_field=True,
    )
    # 向schema中添加字段
    schema.add_field(field_name="pk",datatype=DataType.INT64,is_primary=True)
    schema.add_field(field_name="file_title",datatype=DataType.VARCHAR,max_length=65535)
    schema.add_field(field_name="item_name",datatype=DataType.VARCHAR,max_length=65535)
    # --- 企业级多租户 / ACL / 版本治理字段（V2.1 新增，与 kb_chunks 保持一致）---
    schema.add_field(field_name="parent_id",datatype=DataType.VARCHAR,max_length=1024)
    schema.add_field(field_name="tenant_id",datatype=DataType.VARCHAR,max_length=128)
    schema.add_field(
        field_name="access_roles",
        datatype=DataType.ARRAY,
        element_type=DataType.VARCHAR,
        max_capacity=16,
        max_length=128,
    )
    schema.add_field(field_name="doc_version",datatype=DataType.VARCHAR,max_length=64)
    schema.add_field(field_name="is_active",datatype=DataType.BOOL)
    schema.add_field(field_name="dense_vector",datatype=DataType.FLOAT_VECTOR,dim=1024)
    schema.add_field(field_name="sparse_vector",datatype=DataType.SPARSE_FLOAT_VECTOR)
    # 创建索引 设置索引参数
    index_params = milvus_client.prepare_index_params()
    # 给稠密向量添加索引
    index_params.add_index(
        field_name="dense_vector",
        index_type="HNSW",
        index_name="dense_vector_index",
        metric_type="COSINE",
        params={
            "M": 64,  # 相邻最大的节点数量
            "efConstruction": 100  # 候选的节点数量
        }
    )
    # 给稀疏向量添加索引
    index_params.add_index(
        field_name="sparse_vector",
        index_type="SPARSE_INVERTED_INDEX",
        index_name="sparse_vector_index",
        metric_type="IP",
        params={"inverted_index_algo": "DAAT_MAXSCORE"}
    )
    # 创建集合
    milvus_client.create_collection(
        collection_name=collection_name,
        schema=schema,
        index_params=index_params
    )

    logger.info(f"{collection_name}创建成功~")


@step_log("step_5_insert_item_name_data")
def step_5_insert_item_name_data(item_name, file_title, tenant_id: str = DEFAULT_TENANT,
                                 access_roles=None, doc_version: str = ""):
    """
    商品名称向量入库（无空窗热切换）

    顺序严格为：先写入 is_active=True + doc_version=新版本 → flush 确认 → 再按
    tenant_id + file_title + doc_version != 新版本 清理旧版本。
    先删后插会产生检索空窗，先写后删则任意时刻都至少有一个可用版本。

    说明：过滤表达式使用 escape_milvus_string 转义每个用户可控值（租户/文件名/版本号），
    杜绝引号截断与表达式注入。
    """
    tenant_id = _safe_tenant(tenant_id)
    access_roles = _normalize_access_roles(access_roles)
    doc_version = str(doc_version or "").strip()

    # 调用嵌入模型给item_name生成向量  注意：generate_embeddings接收的参数是文档列表
    #    result->{"dense":[[1024...],[1024...],[1024...]...],"sparse":[{k->tokenid,v->分值},{},{}....]}
    result = generate_embeddings([item_name])
    dense_vector = result["dense"][0]
    sparse_vector = result["sparse"][0]

    # 获取milvus客户端
    milvus_client = get_milvus_client()
    if milvus_client is None:
        logger.error("Milvus 客户端不可用，商品名称向量无法入库")
        raise RuntimeError("Milvus 客户端不可用，商品名称向量无法入库（请检查 MILVUS_URL 配置与 Milvus 服务状态）")
    collection_name = milvus_config.item_name_collection

    # 1) 先写入新版本（不做任何提前删除）
    milvus_client.insert(
        collection_name=collection_name,
        data={
            "file_title": file_title,
            "item_name": item_name,
            "parent_id": "",
            "tenant_id": tenant_id,
            "access_roles": access_roles,
            "doc_version": doc_version,
            "is_active": True,
            "dense_vector": dense_vector,
            "sparse_vector": sparse_vector,
        }
    )
    logger.info(f"向集合{collection_name}中写入新版本商品名称数据成功，version={doc_version}")

    # 2) flush 确认新版本已可被检索；flush 未确认时绝不删除旧版本，避免检索空窗
    try:
        milvus_client.flush(collection_name=collection_name)
    except Exception as e:
        logger.error(
            f"新版本商品名称向量 flush 未确认成功，本轮跳过旧版本清理以避免检索空窗：{e}",
            exc_info=True,
        )
        return

    # 3) 清理旧版本（严格限定同租户 + 同文件，绝不跨租户误删）
    if not doc_version:
        logger.warning("doc_version 为空，跳过商品名称旧版本清理（避免误删全部历史数据）")
        return
    expr = (
        f'tenant_id == "{escape_milvus_string(tenant_id)}" '
        f'and file_title == "{escape_milvus_string(file_title)}" '
        f'and doc_version != "{escape_milvus_string(doc_version)}"'
    )
    try:
        milvus_client.delete(collection_name=collection_name, filter=expr)
        logger.info(f"商品名称旧版本清理完成：tenant={tenant_id}, file={file_title}, 保留版本={doc_version}")
    except Exception as e:
        # 清理失败仅保留冗余旧数据，不影响正确性（新版本已生效），绝不阻断主链路
        logger.error(f"商品名称旧版本清理失败（新版本已生效，旧数据冗余保留）：{e}", exc_info=True)


@node_log("node_item_name_recognition")
def node_item_name_recognition(state: ImportGraphState) -> ImportGraphState:
    """
    节点: 主体识别 (node_item_name_recognition)
    """
    # TODO 1. 添加运行时状态
    add_running_task(task_id=state.get("task_id"),node_name="node_item_name_recognition")
    # TODO 2. 从状态中获取数据并进行校验
    chunks, file_title = step_1_validate_and_get_data(state)
    # TODO 3. 调用模型提取item_name
    item_name: str = step_2_call_llm_return_item_name(chunks, file_title)
    # TODO 4. 回填数据   --- chunk中添加item_name
    step_3_padding_item_name_to_chunks(chunks, item_name)

    # 租户 / ACL / 版本：入口与切分节点已生成，这里做缺省兜底（兼容单节点调试）
    tenant_id = _safe_tenant(state.get("tenant_id"))
    access_roles = _normalize_access_roles(state.get("access_roles"))
    doc_version = (
        str(state.get("doc_version") or "").strip()
        or str((chunks[0] or {}).get("doc_version") or "").strip()
        or uuid.uuid4().hex[:12]
    )

    # TODO 5. 创建Milvus集合(包含schema结构以及索引 + 存量旧集合Schema校验)
    step_4_prepared_item_name_collection()
    # TODO 6. 向量化 并 以无空窗方式写入Milvus（先写新版本，flush 后清理旧版本）
    step_5_insert_item_name_data(item_name, file_title, tenant_id, access_roles, doc_version)

    state["item_name"] = item_name
    state["chunks"] = chunks
    state["tenant_id"] = tenant_id
    state["access_roles"] = access_roles
    state["doc_version"] = doc_version
    # TODO 7.添加结束状态
    add_done_task(task_id=state.get("task_id"),node_name="node_item_name_recognition")
    return state

# ===================== 本地测试方法（直接运行调试，无需启动LangGraph） =====================
def test_node_item_name_recognition():
    """
    商品名称识别节点本地测试方法
    功能：模拟LangGraph流程输入，独立测试node_item_name_recognition节点全链路逻辑
    适用场景：本地开发、调试、单节点功能验证，无需启动整个LangGraph流程
    测试前准备：
        1. 确保项目环境变量配置完成（MILVUS_URL/ITEM_NAME_COLLECTION等）
        2. 确保大模型、Milvus、BGE-M3服务均可正常访问
        3. 确保prompt模板（item_name_recognition/product_recognition_system）已存在
    使用方法：
        直接运行该函数：if __name__ == "__main__": test_node_item_name_recognition()
    """
    logger.info("=== 开始执行商品名称识别节点本地测试 ===")
    try:
        # 1. 构造模拟的ImportGraphState状态（模拟上游节点产出数据）
        mock_state = ImportGraphState({
            "task_id": "test_task_123456",  # 测试任务ID
            "file_title": "华为Mate60 Pro手机使用说明书",  # 模拟文件标题
            "file_name": "华为Mate60Pro说明书.pdf",  # 模拟原始文件名（兜底用）
            "md_path":r"D:\dev\workspace\shopkeeper-brain-demo\output\hak180产品安全手册\hak180产品安全手册_new.md",
            "tenant_id": "default",
            "access_roles": ["public", "rd"],
            "doc_version": "testver000001",
            # 模拟文本切片列表（上游切片节点产出，含title/content字段）
            "chunks": [
                {
                    "title": "产品简介",
                    "parent_title":"产品简介",
                    "parent_id": "default_华为Mate60 Pro手机使用说明书_testver000001_p1",
                    "content": "华为Mate60 Pro是华为公司2023年发布的旗舰智能手机，搭载麒麟9000S芯片，支持卫星通话功能，屏幕尺寸6.82英寸，分辨率2700×1224。"
                },
                {
                    "title": "拍照功能",
                    "parent_title": "拍照功能",
                    "parent_id": "default_华为Mate60 Pro手机使用说明书_testver000001_p2",
                    "content": "华为Mate60 Pro后置5000万像素超光变摄像头+1200万像素超广角摄像头+4800万像素长焦摄像头，支持5倍光学变焦，100倍数字变焦。"
                },
                {
                    "title": "电池参数",
                    "parent_title": "电池参数",
                    "parent_id": "default_华为Mate60 Pro手机使用说明书_testver000001_p3",
                    "content": "电池容量5000mAh，支持88W有线超级快充，50W无线超级快充，反向无线充电功能。"
                }
            ]
        })

        # 2. 调用商品名称识别核心节点
        result_state = node_item_name_recognition(mock_state)

        # 3. 打印测试结果（调试用）
        logger.info("=== 商品名称识别节点本地测试完成 ===")
        logger.info(f"测试任务ID：{result_state.get('task_id')}")
        logger.info(f"最终识别商品名称：{result_state.get('item_name')}")
        logger.info(f"切片数量：{len(result_state.get('chunks', []))}")
        logger.info(f"第一个切片商品名称：{result_state.get('chunks', [{}])[0].get('item_name')}")

    except Exception as e:
        logger.error(f"商品名称识别节点本地测试失败，原因：{str(e)}", exc_info=True)


# 测试方法运行入口：直接执行该文件即可触发测试
if __name__ == "__main__":
    # 执行本地测试
    test_node_item_name_recognition()
