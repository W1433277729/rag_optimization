from typing import TypedDict
import copy
from common.logging.logger import logger

class ImportGraphState(TypedDict):
    """
    图的状态定义，包含所有节点产生和消费的数据字段。
    TypedDict 让我们在代码中能有自动补全和类型检查。
    使用字典式访问（如 state["task_id"]、state.get("chunks")）。
    """
    task_id: str

    # --- 流程控制标记 ---
    is_md_read_enabled: bool
    is_pdf_read_enabled: bool

    # --- 路径相关 ---
    local_dir: str  # 文件夹地址  (pdf -> md  -> 输出的文件夹地址)
    local_file_path: str  # 传入文件地址 不确定md pdf
    file_title: str
    pdf_path: str  # pdf地址 文件 <- local_file_path
    md_path: str   # md地址 文件 <- local_file_path

    # --- 内容数据 ---
    md_content: str
    chunks: list
    item_name: str

    # --- 数据库相关 ---
    embeddings_content: list

    # --- 企业级多租户 / ACL / 版本治理（V2.1 新增）---
    tenant_id: str          # 租户（部门）标识，入库全链路强制隔离维度
    access_roles: list[str]  # 可访问该文档的角色白名单（始终包含 public）
    doc_hash: str           # 原始文件字节 SHA-256，用于入口前置去重
    doc_version: str        # 本次入库版本号（uuid hex），用于无空窗热切换
    skip_import: bool       # True 表示文件未变化，入口节点后直接短路至 END
    parent_docs: list       # 父级章节/整表文档块（Small-to-Big 召回用）

graph_default_state: ImportGraphState = {
    "task_id": "",
    "is_pdf_read_enabled": False,
    "is_md_read_enabled": False,
    "local_dir": "",
    "local_file_path": "",
    "pdf_path": "",
    "md_path": "",
    "file_title": "",
    "md_content": "",
    "chunks": [],
    "item_name": "",
    "embeddings_content": [],
    "tenant_id": "default",
    "access_roles": ["public"],
    "doc_hash": "",
    "doc_version": "",
    "skip_import": False,
    "parent_docs": [],
}


def create_default_state(**overrides) -> ImportGraphState:
    """
    创建默认状态，支持覆盖。
    """
    state = copy.deepcopy(graph_default_state)
    state.update(overrides)
    return state


def get_default_state() -> ImportGraphState:
    """
    返回一个新的状态实例，避免全局变量污染。
    """
    return copy.deepcopy(graph_default_state)

if __name__ == "__main__":
    """
    测试
    """
    # 创建默认状态
    state = create_default_state(local_file_path="万用表RS-12的使用.pdf")
    logger.info(state)