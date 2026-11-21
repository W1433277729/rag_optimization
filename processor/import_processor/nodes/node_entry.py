import hashlib
import os
import sys
import uuid
from pathlib import Path

from common.logging.logger import logger, node_log
from processor.import_processor.state import ImportGraphState
from utils.clients.mongo_parent_store import check_doc_hash_unchanged
from utils.task_utils import add_running_task, add_done_task

# 原始文件 SHA-256 计算时的分块大小：1MB，兼顾大文件内存占用与读取吞吐
SHA256_READ_BLOCK_BYTES = 1024 * 1024
# 默认租户：与 state / milvus_expr_builder 的兜底基线保持一致
DEFAULT_TENANT = "default"


def _safe_tenant(tenant_id) -> str:
    """
    归一化租户标识：None / 空串统一回落 default，避免入口去重维度为空导致跨租户误判
    """
    tenant = str(tenant_id).strip() if tenant_id is not None else ""
    return tenant or DEFAULT_TENANT


def _compute_file_sha256(local_file_path: str) -> str:
    """
    计算原始文件字节的 SHA-256（业务无关，直接对落盘字节取指纹）

    说明：必须基于「原始文件字节」而非 md 解析产物，否则 MinerU 版本差异会造成假变更；
    读取失败（文件被占用/权限不足/路径非法）时返回空串，由调用方保守地继续走完整入库。

    :param local_file_path: 上传文件的本地绝对路径
    :return: 64 位十六进制摘要；异常返回 ""
    """
    if not local_file_path:
        return ""
    try:
        digest = hashlib.sha256()
        with open(local_file_path, "rb") as f:
            for block in iter(lambda: f.read(SHA256_READ_BLOCK_BYTES), b""):
                digest.update(block)
        return digest.hexdigest()
    except Exception as e:
        # 去重失败绝不阻断入库：只是本轮无法跳过昂贵解析
        logger.error(f"读取原始文件计算 SHA-256 失败，本轮跳过去重判断：{local_file_path}，原因：{e}", exc_info=True)
        return ""


def _check_import_needed(tenant_id: str, file_title: str, doc_hash: str) -> bool:
    """
    入口前置去重判断（原始文件 Hash 未变化则整条链路可直接短路）

    mongo_parent_store 内部已做降级，这里再包一层异常隔离：
    任何异常都返回 False（保守判定为「需要入库」），绝不因去重组件故障阻断导入。

    :return: True=文件未变化，可跳过；False=需要正常入库
    """
    if not doc_hash or not file_title:
        return False
    try:
        return bool(check_doc_hash_unchanged(tenant_id, file_title, doc_hash))
    except Exception as e:
        logger.error(f"入口前置去重校验异常，保守继续完整入库：{e}", exc_info=True)
        return False


@node_log("node_entry")
def node_entry(state: ImportGraphState) -> ImportGraphState:
    """
    节点: 入口节点 (node_entry)

    企业级职责：
    1. 校验文件类型、设置 file_title；
    2. 计算原始文件 SHA-256（doc_hash）与本次入库版本号（doc_version）；
    3. 命中「文件未变化」时置 skip_import=True，由路由层（Wave 2）直接短路至 END，
       省掉 MinerU PDF 解析 / VL 图片摘要 / LLM 主体识别 / 向量化的全部算力。
    """
    # TODO 添加到运行中列表
    add_running_task(state.get("task_id"),"node_entry")

    # TODO 从状态中获取local_file_path
    local_file_path = state.get("local_file_path")

    if not local_file_path:
        logger.warning("没有指定上传文件的路径")
        return state

    # TODO 判断文件类型
    if local_file_path.endswith(".md"):
        state["is_md_read_enabled"] = True
        state["is_pdf_read_enabled"] = False

        state["md_path"] = local_file_path
        state["pdf_path"] = None
    elif local_file_path.endswith(".pdf"):
        state["is_pdf_read_enabled"] = True
        state["is_md_read_enabled"] = False

        state["pdf_path"] = local_file_path
        state["md_path"] = None
    else:
        logger.warning(f" 不支持的文件类型: {local_file_path}，终止流程")
        return state
    # D:\dev\workspace\shopkeeper - brain - 0615\doc\hak180产品安全手册.pdf
    # TODO 补充file_title
    # state["file_title"] = local_file_path.split("/")[-1].split(".")[0]
    # state["file_title"] = os.path.basename(local_file_path).split(".")[0]
    # .name 获取文件名(带后缀)    .stem 获取文件名(不带后缀)   .parent 获取当前文件所在的文件夹名   .suffix 获取后缀
    state["file_title"] = Path(local_file_path).stem

    # ===================== 企业级入口前置去重 + 版本治理 =====================
    # 位置要求：必须在校验文件类型/设置 file_title 之后、昂贵解析（MinerU/VL/LLM）之前
    tenant_id = _safe_tenant(state.get("tenant_id"))
    state["tenant_id"] = tenant_id

    doc_hash = _compute_file_sha256(local_file_path)
    state["doc_hash"] = doc_hash
    # 版本号：每次真实入库唯一，作为无空窗热切换的批次标识
    state["doc_version"] = uuid.uuid4().hex[:12]
    # 先重置跳过标记，避免上游状态残留导致误短路
    state["skip_import"] = False

    logger.info(
        f"入口文件指纹：file_title={state['file_title']}, tenant_id={tenant_id}, "
        f"doc_hash={(doc_hash[:12] + '...') if doc_hash else 'N/A'}, doc_version={state['doc_version']}"
    )

    if _check_import_needed(tenant_id, state["file_title"], doc_hash):
        state["skip_import"] = True
        logger.info(
            f"原始文件 Hash 未变化，命中入口前置去重：file_title={state['file_title']}, tenant_id={tenant_id}；"
            f"已设置 skip_import=True，跳过 MinerU 解析 / VL 图片摘要 / LLM 主体识别 / 向量化 / 向量入库"
        )

    # TODO 添加到已完成列表
    add_done_task(state.get("task_id"),"node_entry")
    return state
