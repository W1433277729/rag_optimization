import json
import os
import re
import time
import uuid

from pathlib import Path
from typing import Any, List

from langchain_text_splitters import RecursiveCharacterTextSplitter

from common.logging.logger import logger, node_log, step_log
from processor.import_processor.state import ImportGraphState
from utils.clients.mongo_parent_store import save_parent_docs
from utils.task_utils import add_running_task, add_done_task

# ====================== 全局配置（可根据模型调整）======================
# 文本切块最大长度：单个文本块最多包含 1000 字符（防止过长导致向量失真）
CHUNK_MAX_SIZE = 1000
# 文本切块基准长度：单个文本块理想大小为 600 字符（兼顾语义完整性 + 检索精度）
CHUNK_SIZE = 600
# 文本块重叠长度：相邻块之间重叠 50 字符，保证语义不被切断、上下文连贯
CHUNK_OVERLAP = 50
# 最小碎片阈值：低于这个长度判定为短碎片，需要尝试合并
CHUNK_MIN = 400

# ====================== 表格防腰斩配置 ======================
# 表格单块字符上限：<= 2500 字的整表必须作为单个子块保留，严禁拆散
TABLE_CHUNK_MAX_CHARS = 2500
# 表格表头行数：Markdown 表格前两行（表头行 + 分隔行）必须在每个子表头中强制复制
TABLE_HEADER_LINE_COUNT = 2
# 表格行识别正则：以 | 开头的行视为 Markdown 表格行
TABLE_LINE_RE = re.compile(r"^\s*\|")

# 租户 / ACL 兜底基线：与 milvus_expr_builder 保持一致
DEFAULT_TENANT = "default"
PUBLIC_ROLE = "public"

# 文本精细化切分器：600 字为目标长度，重叠 50 字，优先按段落/句号等自然边界断开
_TEXT_SPLITTER = RecursiveCharacterTextSplitter(
    chunk_size=CHUNK_SIZE,
    chunk_overlap=CHUNK_OVERLAP,
    separators=["\n\n", "\n", "。", "！", "？", "；", "，", " "],
)


def _safe_tenant(tenant_id) -> str:
    """归一化租户标识：None/空串回落 default，避免生成 '<空>_<文件>...' 这类跨租户碰撞的 parent_id"""
    tenant = str(tenant_id).strip() if tenant_id is not None else ""
    return tenant or DEFAULT_TENANT


def _normalize_access_roles(access_roles) -> List[str]:
    """
    归一化角色白名单：
    1. 兼容 None / 逗号分隔字符串 / 可迭代对象；
    2. 去空、去重、排序，保证同一文档每次入库的 ACL 稳定可复现；
    3. 强制包含 public，与在线检索 array_contains_any(access_roles, ["public", ...]) 语义对齐。
    """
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


@step_log("step_1_validate_get_data")
def step_1_validate_get_data(state):
    # 从状态中获取数据
    md_content = state.get("md_content")
    file_title = state.get("file_title")
    md_path = state.get("md_path")

    # 校验是否存在
    if not md_content:
        if (not md_path) or (not Path(md_path).is_file()):
            # md_path为空,或者是不存在(不是文件)
            logger.error(f"md_content内容为空,md_path也为空或者没有对应的文件,业务无法继续,提前终止!")
            raise ValueError(f"md_content内容为空,md_path也为空或者没有对应的文件,业务无法继续,提前终止!")
        md_content = Path(md_path).read_text(encoding="utf-8")
        state["md_content"] = md_content

    if not file_title:
        # 文件名为空
        file_title = Path(md_path).stem
        logger.warning(f"状态中没有file_title为空,从md_path中获取:{file_title}")
        state['file_title'] = file_title

    # 注意：不同的操作系统，对于md文档中换行表现是不一样的    这里做一个统一   换行就用\n
    md_content = md_content.replace("\r\n", "\n").replace("\r", "\n")

    return md_content,file_title,md_path


def _append_chapter(chunks: list[dict[str, Any]], title: str, lines: list[str], file_title: str) -> None:
    """把一章的正文行落成一个章节原文块（content = 标题 + 正文，供父块与下游复用）"""
    body = "\n".join(lines).strip("\n").strip()
    content = f"{title}\n{body}" if body else title
    chunks.append({
        "title": title,
        "content": content,
        "file_title": file_title
    })


@step_log("step_2_split_document_by_title")
def step_2_split_document_by_title(md_content:str, file_title:str)->list[dict[str, Any]]:
    # 最终返回的列表
    chunks:list[dict[str, Any]] = []

    # 当前激活的完整嵌套标题     例如：   # 标题1_## 标题2
    current_title :str|None = None

    # chunk正文内容缓存区     存放当前标题下的正文与代码行
    current_content_lines:list[str] = []

    # 孤儿数据缓存区
    orphan_lines: list[str] = []

    # 标记位  标记记录到孤儿数据缓存区的内容是否被成功合并到了首个chunk中
    has_flushed_first_chunk:bool = False

    # 标记位  标记是不是代码
    is_code:bool = False

    # 多级标题栈   : 用于标记H1~H6标题    例如:["H1","H2",None,"H4"]
    heading_stack:list[str] = []

    # 对md_content进行按行切割
    document_lines = md_content.split("\n")

    # 匹配标题的正则表达式
    title_reg = re.compile(r"^#{1,6}\s.+")

    # 对整个文档所有行进行遍历
    for line in document_lines:
        # 取出当前行的前后空格
        line_strip = line.strip()

        if not line_strip:
            # 空行必须保留「一个」作为分隔符：Markdown 相邻表格之间只靠空行分隔，
            # 若一律丢弃，两张不同的表会被误判成同一张表，导致表头复制与表格切分全部失真
            buffer = current_content_lines if current_title else orphan_lines
            if buffer and buffer[-1] != "":
                buffer.append("")
            continue

        # 判断是不是代码标记
        if line_strip.startswith("```") or line_strip.startswith("~~~"):
            # 状态取反操作 ，对应的代码块的进入和跳出两种状态
            is_code = not is_code
            if not current_title:
                orphan_lines.append(line_strip)
            else:
                current_content_lines.append(line_strip)
            continue

        if is_code:
            # 如果是代码，将代码添加到孤儿数据列表或者内容列表中  保留代码格式
            if not current_title:
                orphan_lines.append(line)
            else:
                current_content_lines.append(line)
            continue

        # 判断是不是标题
        if title_reg.match(line_strip):
            # 说明是标题
            # 获取当前标题级别
            heading_level = len(line_strip) - len(line_strip.lstrip("#"))
            if current_title and len(current_content_lines) > 0:
                if not has_flushed_first_chunk and len(orphan_lines) > 0:
                    # 如果有孤儿数据 ，将孤儿数据 放到正文前
                    current_content_lines = orphan_lines + current_content_lines
                    has_flushed_first_chunk = True
                    orphan_lines = []
                _append_chapter(chunks, current_title, current_content_lines, file_title)
                # 清空正文缓存区
                current_content_lines = []

            # 维护多级标题栈
            while len(heading_stack) < heading_level:
                # 处理跳级的情况
                heading_stack.append(None)

            # 保留当前栈中元素和标题层级匹配
            heading_stack = heading_stack[:heading_level]
            # 替换栈中对应的标题名
            heading_stack[heading_level - 1] = line_strip

            # 给current_title赋值  拼接heading_stack中不为空的标题
            current_title = "_".join([h for h in heading_stack if h])
            continue
        else:
            # 说明不是标题，当做正文进行处理
            if not current_title:
                orphan_lines.append(line)
            else:
                current_content_lines.append(line)

    # 循环结束之后，对最后一个标题下的内容进行处理
    if current_title and (len(current_content_lines) > 0 or (not has_flushed_first_chunk and len(orphan_lines) > 0)):
        if not has_flushed_first_chunk and len(orphan_lines):
            current_content_lines = orphan_lines + current_content_lines
            has_flushed_first_chunk = True
            orphan_lines = []
        _append_chapter(chunks, current_title, current_content_lines, file_title)
    elif (not current_title) and len(orphan_lines):
        chunks.append({
            "title": file_title,
            "content": "\n".join(orphan_lines).strip("\n").strip(),
            "file_title": file_title
        })
    logger.info(f"已经根据标题进行多级切块（极简稳健版），现有的块: {len(chunks)}")
    return chunks


@step_log("split_chapter_segments")
def split_chapter_segments(body: str) -> list[tuple[str, list[str]]]:
    """
    把一章正文按「表格块 / 普通正文块」切成有序片段

    规则：
    - 连续以 | 开头的行 → 一个完整表格块（空行或非表格行意味着表格结束，
      两张表绝不合并，杜绝表头错位）；
    - 其余非空行 → 普通正文块；
    - 空行保留在正文块内部作为段落分隔，供文本切分器优先在段落边界断开。

    :param body: 章节正文（不含标题行）
    :return: [("table"|"text", lines)]
    """
    segments: list[tuple[str, list[str]]] = []
    table_buf: list[str] = []
    text_buf: list[str] = []

    def _flush_table() -> None:
        if table_buf:
            segments.append(("table", list(table_buf)))
            table_buf.clear()

    def _flush_text() -> None:
        if text_buf:
            lines = list(text_buf)
            # 去掉首尾空行，避免切出纯空白块
            while lines and not lines[0].strip():
                lines.pop(0)
            while lines and not lines[-1].strip():
                lines.pop()
            if lines:
                segments.append(("text", lines))
            text_buf.clear()

    for line in body.split("\n"):
        if TABLE_LINE_RE.match(line):
            # 表格行：先把累计的正文落盘，再进入表格累积
            _flush_text()
            table_buf.append(line.rstrip())
        elif not line.strip():
            # 空行：结束当前表格块（关键：相邻两张表不会被并成一张）
            _flush_table()
            if text_buf:
                text_buf.append("")
        else:
            _flush_table()
            text_buf.append(line)

    _flush_table()
    _flush_text()
    return segments


@step_log("split_table_block")
def split_table_block(table_lines: list[str], max_chars: int = TABLE_CHUNK_MAX_CHARS) -> list[str]:
    """
    表格行级切分（严禁从表格中间/某一行内部切断）

    策略：
    1. 整表长度 <= max_chars：原样返回整表，作为单个子块；
    2. 整表超长：只允许在「行边界」断开，且每个子块强制复制原表前两行表头
       （表头行 + 分隔行），保证每个子块都是可独立理解的合法 Markdown 表格；
    3. 单行本身超长时该行独立成块（仍带表头），绝不截断行内容。

    :param table_lines: 表格全部行（含表头）
    :param max_chars: 单块字符上限
    :return: 表格子块文本列表
    """
    if not table_lines:
        return []

    whole = "\n".join(table_lines)
    if len(whole) <= max_chars:
        return [whole]

    # 表头 = 前两行（表头行 + 分隔行）；不足两行时全量作为表头
    header_lines = table_lines[:TABLE_HEADER_LINE_COUNT]
    data_rows = table_lines[TABLE_HEADER_LINE_COUNT:]
    header_text = "\n".join(header_lines)

    if not data_rows:
        # 只有表头的超长表格（极少见）：无法行级切分，原样保留，绝不动刀
        return [whole]

    pieces: list[str] = []
    current_lines: list[str] = [header_text]
    current_len: int = len(header_text) + 1

    for row in data_rows:
        row_len = len(row) + 1
        # 仅当当前块已有数据行、且再放一行会超限时才断开（保证块内至少有一行数据）
        if len(current_lines) > 1 and current_len + row_len > max_chars:
            pieces.append("\n".join(current_lines))
            current_lines = [header_text]
            current_len = len(header_text) + 1
        current_lines.append(row)
        current_len += row_len

    if len(current_lines) > 1:
        pieces.append("\n".join(current_lines))

    logger.info(
        f"超长表格已按行切分为 {len(pieces)} 个子表，每块均复制原表前 "
        f"{min(TABLE_HEADER_LINE_COUNT, len(header_lines))} 行表头"
    )
    return pieces


def _build_table_chunks(chapter_title: str, table_lines: list[str]) -> list[dict[str, Any]]:
    """把单个表格块转成子块列表（不做任何跨表格合并）"""
    pieces = split_table_block(table_lines)
    total = len(pieces)
    return [
        {
            "parent_title": chapter_title,
            "title": chapter_title,
            "content": piece,
            "chunk_type": "table",
            "table_part": index,
            "table_part_total": total,
            "is_table": True,
        }
        for index, piece in enumerate(pieces, start=1)
    ]


def _build_text_chunks(chapter_title: str, text_lines: list[str]) -> list[dict[str, Any]]:
    """普通正文按 600 字切分（表格块永不进入本函数，避免表格被文本切分器腰斩）"""
    text = "\n".join(text_lines).strip("\n").strip()
    if not text:
        return []
    return [
        {
            "parent_title": chapter_title,
            "title": chapter_title,
            "content": piece,
            "chunk_type": "text",
            "is_table": False,
        }
        for piece in _TEXT_SPLITTER.split_text(text)
    ]


def _merge_short_text_chunks(chunks: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """
    合并同章节内相邻的短文本块，减少碎片

    严格约束：
    - 只合并 chunk_type == "text" 的块，表格块绝不参与合并（杜绝把表格与正文拼在一起）；
    - 合并后长度不超过 CHUNK_MAX_SIZE，避免长块向量失真。
    """
    merged: list[dict[str, Any]] = []
    base_chunk: dict[str, Any] | None = None

    for next_chunk in chunks:
        if base_chunk is None:
            base_chunk = next_chunk
            continue

        both_text = base_chunk.get("chunk_type") == "text" and next_chunk.get("chunk_type") == "text"
        base_content = base_chunk.get("content") or ""
        next_content = next_chunk.get("content") or ""
        can_merge = (
            both_text
            and len(base_content) < CHUNK_MIN
            and (len(base_content) + len(next_content) + 1) <= CHUNK_MAX_SIZE
        )

        if can_merge:
            base_chunk["content"] = f"{base_content}\n{next_content}"
        else:
            merged.append(base_chunk)
            base_chunk = next_chunk

    if base_chunk is not None:
        merged.append(base_chunk)

    logger.info(f"完成小于 {CHUNK_MIN} 的短文本块合并,合并后的数量:{len(merged)}")
    return merged


@step_log("step_3_build_parent_child_chunks")
def step_3_build_parent_child_chunks(
        title_chunks: list[dict[str, Any]],
        tenant_id: str,
        access_roles: list[str],
        file_title: str,
        doc_version: str,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """
    Parent-Child 父子切分（表格防腰斩）

    - Parent：每个完整 H1–H6 章节（或整张表格所在的章节）生成唯一 parent_id，
      全文存入 parent_docs，供在线检索 Small-to-Big 回捞完整上下文；
    - Child：表格整表 <= 2500 字时单块保留；超长时按行切且每块复制原表前两行表头；
      普通正文按 600 字切分；所有子块强制携带 parent_id / tenant_id / doc_version / access_roles。

    :return: (子块列表, 父块列表)
    """
    child_chunks: list[dict[str, Any]] = []
    parent_docs: list[dict[str, Any]] = []

    for chapter_index, chapter in enumerate(title_chunks, start=1):
        chapter_title = str(chapter.get("title") or file_title).strip() or file_title
        full_content = str(chapter.get("content") or "")

        # parent_id 生成规则（任务契约固定格式）：租户 + 文件名 + 版本 + 章序号
        parent_id = f"{tenant_id}_{file_title}_{doc_version}_p{chapter_index}"

        # 章节正文 = content 去掉首行标题
        body = full_content
        title_prefix = f"{chapter_title}\n"
        if body.startswith(title_prefix):
            body = body[len(title_prefix):]
        elif body.strip() == chapter_title:
            body = ""

        chapter_chunks: list[dict[str, Any]] = []
        has_table = False
        for segment_type, segment_lines in split_chapter_segments(body):
            if segment_type == "table":
                has_table = True
                chapter_chunks.extend(_build_table_chunks(chapter_title, segment_lines))
            else:
                chapter_chunks.extend(_build_text_chunks(chapter_title, segment_lines))

        # 仅合并文本碎片，表格块绝对不参与合并
        chapter_chunks = _merge_short_text_chunks(chapter_chunks)

        # 统一编号 + 回填 Parent-Child / 租户 / ACL / 版本元数据
        for part, chunk in enumerate(chapter_chunks, start=1):
            chunk["parent_title"] = chapter_title
            chunk["title"] = f"{chapter_title}_{part}"
            chunk["part"] = part
            chunk["file_title"] = file_title
            chunk["parent_id"] = parent_id
            chunk["tenant_id"] = tenant_id
            chunk["doc_version"] = doc_version
            chunk["access_roles"] = list(access_roles)

        child_chunks.extend(chapter_chunks)

        # 父块：完整章节原文（Small-to-Big 回捞后的替换文本）
        parent_docs.append({
            "parent_id": parent_id,
            "tenant_id": tenant_id,
            "file_title": file_title,
            "doc_version": doc_version,
            "parent_title": chapter_title,
            "title": chapter_title,
            "text": full_content,
            "content": full_content,
            "chunk_count": len(chapter_chunks),
            "has_table": has_table,
            "updated_at": time.time(),
        })

    logger.info(
        f"Parent-Child 切分完成：章节/父块 {len(parent_docs)} 个，子块 {len(child_chunks)} 个，"
        f"tenant={tenant_id}, doc_version={doc_version}"
    )
    return child_chunks, parent_docs


@step_log("step_4_padding_chunks_metadata")
def step_4_padding_chunks_metadata(define_chunks):
    """兜底补齐元数据（parent_title / part / parent_id 等），保证下游字段完整不缺失"""
    for chunk in define_chunks:
        if not chunk.get("parent_title"):
            chunk["parent_title"] = chunk.get("title")

        if "part" not in chunk:
            chunk["part"] = 1

        # parent_id 缺失意味着该块无法回捞父章节，必须显式告警而不是静默写入孤儿块
        if not chunk.get("parent_id"):
            logger.warning(f"子块缺少 parent_id，将无法 Small-to-Big 回捞：title={chunk.get('title')}")
        if not chunk.get("doc_version"):
            logger.warning(f"子块缺少 doc_version，无空窗热切换将无法定位版本：title={chunk.get('title')}")
    logger.info(f"完成chunks的元素补充,所有属性都完整!")


@step_log("step_5_backup_chunks_json")
def step_5_backup_chunks_json(define_chunks, md_path):
    # 定义要写到磁盘的路径
    md_path_obj = Path(md_path)
    json_path_obj:Path = md_path_obj.parent / f"{Path(md_path).stem}.json"

    # 将chunk内容写到磁盘中   json.dumps将python对象转换为json字符串
    json_path_obj.write_text(json.dumps(define_chunks, ensure_ascii=False, indent=4), encoding="utf-8")
    logger.info(f"完成chunks数据的备份,备份位置:{str(json_path_obj)}")


@step_log("step_6_persist_parent_docs")
def step_6_persist_parent_docs(parent_docs: list[dict[str, Any]]) -> None:
    """
    持久化父块到 MongoDB（MongoDB 不可用时由 mongo_parent_store 内部降级，不影响向量入库）

    说明：父块写入必须发生在子块向量入库之前完成，保证在线检索命中子块时一定能回捞到父章节。
    """
    if not parent_docs:
        logger.warning("parent_docs 为空，跳过父块持久化")
        return
    try:
        save_parent_docs(parent_docs)
    except Exception as e:
        # 双保险：父块存储异常绝不阻断入库主链路（子块原文仍可独立召回）
        logger.error(f"父文档块持久化异常，已降级继续入库：{e}", exc_info=True)


@node_log("node_document_split")
def node_document_split(state: ImportGraphState) -> ImportGraphState:
    """
    节点: 文档切分 (node_document_split)
    """
    # TODO 1. 添加到运行时列表
    add_running_task(state.get("task_id"),"node_document_split")
    # TODO 2. 从状态中获取数据并进行校验
    md_content, file_title, md_path = step_1_validate_get_data(state)

    # 租户 / ACL / 版本：入口节点已生成，此处做缺省兜底（兼容单节点调试 / 历史任务）
    tenant_id = _safe_tenant(state.get("tenant_id"))
    access_roles = _normalize_access_roles(state.get("access_roles"))
    doc_version = str(state.get("doc_version") or "").strip() or uuid.uuid4().hex[:12]

    # TODO 3. 根据标题进行语义切割   list[{"title":"","content":"","file_title":""}]   title:md文档的标题    file_title:文件名
    title_chunks: list[dict[str, Any]] = step_2_split_document_by_title(md_content, file_title)

    # TODO 4. Parent-Child 切分（表格防腰斩 + 全量子块携带 parent_id）
    define_chunks, parent_docs = step_3_build_parent_child_chunks(
        title_chunks, tenant_id, access_roles, file_title, doc_version
    )

    # TODO 5. 兜底补充元数据信息 (parent_title, part, parent_id ...)
    step_4_padding_chunks_metadata(define_chunks)

    # TODO 6. 将切割后的chunk持久化到磁盘上
    step_5_backup_chunks_json(define_chunks, md_path)

    # TODO 7. 父块持久化至 MongoDB（先父后子，保证 Small-to-Big 回捞无空窗）
    step_6_persist_parent_docs(parent_docs)

    # TODO 8. 更新状态
    state["chunks"] = define_chunks
    state["parent_docs"] = parent_docs
    state["tenant_id"] = tenant_id
    state["access_roles"] = access_roles
    state["doc_version"] = doc_version
    # TODO 9. 添加到已完成列表
    add_done_task(state.get("task_id"),"node_document_split")
    return state

if __name__ == '__main__':
    """
    单元测试：联合node_md_img（图片处理节点）进行集成测试
    测试条件：1.已配置.env（MinIO/大模型环境） 2.存在测试MD文件 3.能导入node_md_img
    测试流程：先运行图片处理→再运行文档切分，验证端到端流程
    """

    """本地测试入口：单独运行该文件时，执行MD图片处理全流程测试"""
    from utils.path_util import PROJECT_ROOT
    from processor.import_processor.nodes.node_md_img import node_md_img

    logger.info(f"本地测试 - 项目根目录：{PROJECT_ROOT}")

    # 测试MD文件路径（需手动将测试文件放入对应目录）
    test_md_name = os.path.join(r"output\hak180产品安全手册", "hak180产品安全手册_new.md")
    # test_md_name = os.path.join(r"output\hak180产品安全手册", "test.md")
    test_md_path = os.path.join(PROJECT_ROOT, test_md_name)

    # 校验测试文件是否存在
    if not os.path.exists(test_md_path):
        logger.error(f"本地测试 - 测试文件不存在：{test_md_path}")
        logger.info("请检查文件路径，或手动将测试MD文件放入项目根目录的output目录下")
    else:
        # 构造测试状态对象，模拟流程入参
        test_state = {
            "md_path": test_md_path,
            "task_id": "test_task_123456",
            "md_content": "",
            "file_title": "hak180产品安全手册",
            "local_dir":os.path.join(PROJECT_ROOT, "output"),
        }
        logger.info("开始本地测试 - MD图片处理全流程")
        # 执行核心处理流程
        # result_state = node_md_img(test_state)
        # logger.info(f"本地测试完成 - 处理结果状态：{result_state}")
        # logger.info("\n=== 开始执行文档切分节点集成测试 ===")

        logger.info(">> 开始运行当前节点：node_document_split（文档切分）")
        final_state = node_document_split(test_state)
        # final_chunks = final_state.get("chunks", [])
        # logger.info(f"✅ 测试成功：最终生成{len(final_chunks)}个有效Chunk{final_chunks}")
