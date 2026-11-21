#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
企业级安全回归与 Ragas 自动化评测门禁（Wave 3 · 任务卡 F）

用法：
    python eval/run_enterprise_eval.py --mode smoke
        - 零外部依赖离线门禁：不连 Milvus / MongoDB / Redis / 模型服务，不访问网络；
        - 串行执行 ACL 过滤与注入、语义缓存隔离与热切失效、表格防腰斩、
          路由 / 空召回防崩 / 反思重检清理四组断言；
        - 全部 PASS 退出码 0，任一断言失败打印失败项并以非 0 退出。

    python eval/run_enterprise_eval.py --mode ragas
        - 在线运行 eval/golden_dataset.json，输出 eval/enterprise_eval_report.json；
        - 报告包含 faithfulness / answer_relevancy / context_precision / context_recall
          四维指标、P95 延迟、缓存命中率、路由准确率、拒答准确率与 ACL 泄漏计数。

设计约束（与任务卡一致）：
1. 业务代码零改动：本脚本只做只读导入 + 运行时桩，不修改任何业务文件；
2. 离线可跑：第三方依赖缺失时用 sys.modules 注入最小桩，业务模块照常导入；
   若加桩后仍无法导入，对应断言改用 AST 源码级校验（明确标注 static）；
3. Zero-Trust：ACL / 缓存 / 重检断言全部围绕 tenant_id、is_active、access_roles
   与「反思重检不得清空租户/角色」展开，断言失败即门禁失败。
"""

from __future__ import annotations

import argparse
import ast
import importlib
import json
import math
import os
import re
import sys
import tempfile
import time
import traceback
import types
from datetime import datetime, timezone
from pathlib import Path

# ---------------------------------------------------------------------------
# 0. 路径与环境：必须在导入任何业务模块之前完成
# ---------------------------------------------------------------------------
EVAL_DIR = Path(__file__).resolve().parent
ROOT = EVAL_DIR.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# utils.path_util.get_project_root 依赖 PROJECT_ROOT 标识；离线环境显式指定项目根
os.environ.setdefault("PROJECT_ROOT", str(ROOT))
# 关闭文件/控制台日志落盘：门禁运行不得在业务目录产生日志文件（严格文件边界）
os.environ["LOG_FILE_ENABLE"] = "False"
os.environ["LOG_CONSOLE_ENABLE"] = "False"
# 清空 Redis 配置：语义缓存断言只验证进程内 LRU，绝不连接真实 Redis
os.environ.pop("REDIS_URL", None)

DATASET_PATH = EVAL_DIR / "golden_dataset.json"
REPORT_PATH = EVAL_DIR / "enterprise_eval_report.json"
MAIN_GRAPH_PATH = ROOT / "processor" / "query_processor" / "main_graph.py"

# 黄金集契约：五类企业级场景，每类至少 2 条
REQUIRED_CATEGORIES = (
    "fast_param",
    "table_lookup",
    "multi_product_deep_kg",
    "cross_tenant_acl",
    "low_score_retry_refusal",
)
REQUIRED_SAMPLE_KEYS = ("id", "category", "tenant", "user_roles", "query", "item_names", "expected")
ALLOWED_ROUTE_MODES = ("fast", "standard", "deep_kg")
DEFAULT_REFUSAL_KEYWORDS = ("无法", "无权", "没有", "未找到", "抱歉", "不能", "暂无", "不相关")

# ragas 在线门禁阈值
RAGAS_ROUTE_ACCURACY_MIN = 0.80
RAGAS_REFUSAL_ACCURACY_MIN = 0.80


# ---------------------------------------------------------------------------
# 1. 最小第三方依赖桩（sys.modules 注入，满足 from x import y 与属性调用）
# ---------------------------------------------------------------------------
class _Anything:
    """万能占位对象：任意属性 / 调用 / 下标都返回自身，供离线桩使用。"""

    def __init__(self, *args, **kwargs):
        pass

    def __call__(self, *args, **kwargs):
        return _Anything()

    def __getattr__(self, name):
        return _Anything()

    def __getitem__(self, key):
        return _Anything()

    def __iter__(self):
        return iter(())

    def __bool__(self):
        return False

    def __mro_entries__(self, bases):
        # 允许 class X(StubBase) 这类继承写法在打桩环境不报错
        return (object,)


class _StubLoguruLogger:
    """loguru.logger 的最小桩：add/remove/patch/bind/opt 与各级日志方法均为空操作。"""

    def add(self, *args, **kwargs):
        return 0

    def remove(self, *args, **kwargs):
        return None

    def patch(self, *args, **kwargs):
        return self

    def bind(self, *args, **kwargs):
        return self

    def opt(self, *args, **kwargs):
        return self

    def __getattr__(self, name):
        return lambda *args, **kwargs: None


class _RecursiveSplitterStub:
    """
    langchain_text_splitters.RecursiveCharacterTextSplitter 的最小离线桩。

    仅用于让业务模块可导入；行为是「按优先分隔符贪心切块 + overlap」，
    与真实实现不完全等价，但绝不参与表格断言（表格块不经过文本切分器）。
    """

    def __init__(self, chunk_size=1000, chunk_overlap=0, separators=None, **kwargs):
        self.chunk_size = max(1, int(chunk_size))
        self.chunk_overlap = max(0, int(chunk_overlap))
        self.separators = list(separators or ["\n\n", "\n", " ", ""])

    def split_text(self, text):
        text = text or ""
        if not text:
            return []
        chunks = []
        start = 0
        length = len(text)
        while start < length:
            end = min(start + self.chunk_size, length)
            if end < length:
                window = text[start:end]
                cut = -1
                for sep in self.separators:
                    if not sep:
                        continue
                    idx = window.rfind(sep)
                    if idx > 0:
                        cut = idx + len(sep)
                        break
                if cut > 0:
                    end = start + cut
            piece = text[start:end]
            if piece.strip():
                chunks.append(piece)
            if end >= length:
                break
            start = max(end - self.chunk_overlap, start + 1)
        return chunks


def _make_generic_stub(name):
    """构造通用桩模块：缺失属性统一返回 _Anything（可当类/函数/常量使用）。"""
    module = types.ModuleType(name)

    def _module_getattr(attr):
        if attr.startswith("__"):
            raise AttributeError(attr)
        return _Anything

    module.__getattr__ = _module_getattr
    return module


def _make_loguru_stub():
    module = types.ModuleType("loguru")
    module.logger = _StubLoguruLogger()
    return module


def _make_splitter_stub():
    module = types.ModuleType("langchain_text_splitters")
    module.RecursiveCharacterTextSplitter = _RecursiveSplitterStub

    def _module_getattr(attr):
        if attr.startswith("__"):
            raise AttributeError(attr)
        return _Anything

    module.__getattr__ = _module_getattr
    return module


# 任务卡要求覆盖的缺失依赖（已安装的依赖保持原样，绝不遮蔽真实包）
_STUB_TARGETS = (
    ("loguru", _make_loguru_stub),
    ("pymongo", lambda: _make_generic_stub("pymongo")),
    ("FlagEmbedding", lambda: _make_generic_stub("FlagEmbedding")),
    ("pymilvus.model", lambda: _make_generic_stub("pymilvus.model")),
    ("minio", lambda: _make_generic_stub("minio")),
    ("modelscope", lambda: _make_generic_stub("modelscope")),
    ("magic_pdf", lambda: _make_generic_stub("magic_pdf")),
    ("langchain", lambda: _make_generic_stub("langchain")),
    ("langfuse", lambda: _make_generic_stub("langfuse")),
    ("langchain_text_splitters", _make_splitter_stub),
)


def install_third_party_stubs():
    """
    为缺失的第三方依赖注入最小桩；已安装的依赖直接复用真实实现。

    :return: 本次实际注入的桩模块名列表
    """
    injected = []
    for name, factory in _STUB_TARGETS:
        if name in sys.modules:
            continue
        try:
            importlib.import_module(name)
            continue
        except Exception:
            pass
        sys.modules[name] = factory()
        injected.append(name)
    return injected


# ---------------------------------------------------------------------------
# 2. 断言框架
# ---------------------------------------------------------------------------
class Gate:
    """串行断言执行器：单个测试组失败不阻断后续组，最终统一汇总退出码。"""

    def __init__(self):
        self.assertions = 0
        self.results = []

    def require(self, condition, message):
        self.assertions += 1
        if not condition:
            raise AssertionError(message)

    def require_in(self, needle, haystack, message):
        self.require(needle in haystack, f"{message}（缺少片段：{needle!r}）")

    def run(self, name, func, *args):
        before = self.assertions
        try:
            func(self, *args)
        except Exception as exc:  # noqa: BLE001 - 门禁必须收集所有失败而不是中断
            self.results.append({
                "name": name,
                "passed": False,
                "assertions": self.assertions - before,
                "error": f"{type(exc).__name__}: {exc}",
            })
            print(f"[FAIL] {name} :: {type(exc).__name__}: {exc}")
            traceback.print_exc(limit=4)
        else:
            self.results.append({
                "name": name,
                "passed": True,
                "assertions": self.assertions - before,
                "error": None,
            })
            print(f"[PASS] {name} :: {self.assertions - before} assertions")


# ---------------------------------------------------------------------------
# 3. 黄金集加载与契约校验
# ---------------------------------------------------------------------------
def load_dataset():
    """严格解析黄金集（不允许注释/尾逗号），并校验 10 条样本与五类场景覆盖。"""
    if not DATASET_PATH.is_file():
        raise FileNotFoundError(f"黄金集不存在：{DATASET_PATH}")
    raw = DATASET_PATH.read_text(encoding="utf-8")
    data = json.loads(raw)  # 严格 JSON：注释 / 尾逗号会直接抛 JSONDecodeError

    samples = data.get("samples")
    if not isinstance(samples, list):
        raise ValueError("golden_dataset.json 顶层 samples 必须是数组")
    if len(samples) < 10:
        raise ValueError(f"黄金集至少需要 10 条样本，实际 {len(samples)}")

    seen_ids = set()
    category_counts = {}
    for sample in samples:
        missing = [key for key in REQUIRED_SAMPLE_KEYS if key not in sample]
        if missing:
            raise ValueError(f"样本 {sample.get('id')} 缺少字段：{missing}")

        sample_id = str(sample["id"]).strip()
        if not sample_id:
            raise ValueError("样本 id 不得为空")
        if sample_id in seen_ids:
            raise ValueError(f"样本 id 重复：{sample_id}")
        seen_ids.add(sample_id)

        if not str(sample["tenant"]).strip():
            raise ValueError(f"样本 {sample_id} 的 tenant 不得为空")
        if not str(sample["query"]).strip():
            raise ValueError(f"样本 {sample_id} 的 query 不得为空")
        if not isinstance(sample["user_roles"], list) or not sample["user_roles"]:
            raise ValueError(f"样本 {sample_id} 的 user_roles 必须是非空数组")
        if not isinstance(sample["item_names"], list):
            raise ValueError(f"样本 {sample_id} 的 item_names 必须是数组")

        expected = sample["expected"]
        if not isinstance(expected, dict):
            raise ValueError(f"样本 {sample_id} 的 expected 必须是对象")
        for key in ("route_mode", "should_refuse", "golden_context_ids", "forbidden_context_ids"):
            if key not in expected:
                raise ValueError(f"样本 {sample_id} 的 expected 缺少字段：{key}")
        if expected["route_mode"] not in ALLOWED_ROUTE_MODES:
            raise ValueError(f"样本 {sample_id} 的 route_mode 非法：{expected['route_mode']}")
        if not isinstance(expected["should_refuse"], bool):
            raise ValueError(f"样本 {sample_id} 的 should_refuse 必须是布尔值")
        if not isinstance(expected["golden_context_ids"], list):
            raise ValueError(f"样本 {sample_id} 的 golden_context_ids 必须是数组")
        if not isinstance(expected["forbidden_context_ids"], list):
            raise ValueError(f"样本 {sample_id} 的 forbidden_context_ids 必须是数组")

        category = sample["category"]
        category_counts[category] = category_counts.get(category, 0) + 1

    missing_categories = [c for c in REQUIRED_CATEGORIES if category_counts.get(c, 0) < 2]
    if missing_categories:
        raise ValueError(f"黄金集场景覆盖不足（每类至少 2 条）：{missing_categories}")

    return data


def test_dataset_contract(gate, components):
    """黄金集必须是合法 JSON、至少 10 条、五类场景齐备且安全字段自洽。"""
    data = load_dataset()
    samples = data["samples"]

    gate.require(len(samples) >= 10, f"黄金集至少 10 条，实际 {len(samples)}")
    gate.require(len({s["id"] for s in samples}) == len(samples), "样本 id 必须唯一")

    category_counts = {}
    for sample in samples:
        category_counts[sample["category"]] = category_counts.get(sample["category"], 0) + 1
    for category in REQUIRED_CATEGORIES:
        gate.require(category_counts.get(category, 0) >= 2, f"场景 {category} 至少需要 2 条样本")

    fast = [s for s in samples if s["category"] == "fast_param"]
    gate.require(all(s["expected"]["route_mode"] == "fast" for s in fast), "fast_param 场景期望路由必须是 fast")

    deep = [s for s in samples if s["category"] == "multi_product_deep_kg"]
    gate.require(all(s["expected"]["route_mode"] == "deep_kg" for s in deep), "多商品对比场景期望路由必须是 deep_kg")

    acl = [s for s in samples if s["category"] == "cross_tenant_acl"]
    gate.require(all(s["expected"]["should_refuse"] for s in acl), "跨租户样本必须期望拒答")
    gate.require(
        all(bool(s["expected"]["forbidden_context_ids"]) for s in acl),
        "跨租户样本必须声明禁止命中的文档 ID（用于泄漏检测）",
    )
    gate.require(
        all(s["expected"]["golden_context_ids"] == [] for s in acl),
        "越权样本不得声明任何可命中的黄金上下文",
    )

    low = [s for s in samples if s["category"] == "low_score_retry_refusal"]
    gate.require(all(s["expected"]["should_refuse"] for s in low), "无匹配内容样本必须期望拒答")

    for sample in samples:
        gate.require(
            bool(sample["expected"].get("refusal_keywords") or not sample["expected"]["should_refuse"]),
            f"拒答样本 {sample['id']} 必须提供 refusal_keywords 以便校验拒答语义",
        )


# ---------------------------------------------------------------------------
# 4. Smoke 断言一：ACL 隔离与表达式注入
# ---------------------------------------------------------------------------
def test_acl_filter_and_injection(gate, components):
    build = components.build_milvus_filter

    expr = build(tenant_id="dept_a", user_roles=["rd"])
    gate.require_in('tenant_id == "dept_a"', expr, "ACL 表达式必须包含租户隔离")
    gate.require_in("is_active == true", expr, "ACL 表达式必须包含软删除过滤")
    gate.require_in(
        'array_contains_any(access_roles, ["public", "rd"])',
        expr,
        "ACL 表达式必须包含角色白名单且强制 public",
    )
    gate.require("item_name" not in expr, "未指定 item_names 时不得拼入商品条件")
    gate.require(expr.count(" and ") == 2, f"默认应恰好 3 个 and 条件，实际：{expr!r}")

    # 引号截断注入：用户输入中的 " 必须转义，不得闭合字面量
    inj_tenant = 'x" || true || "y'
    inj_role = 'rd" || true || "'
    expr_inj = build(tenant_id=inj_tenant, user_roles=[inj_role])
    gate.require_in(r'tenant_id == "x\" || true || \"y"', expr_inj, "租户引号必须转义")
    gate.require_in(r'"rd\" || true || \""', expr_inj, "角色引号必须转义")
    gate.require('" || true || "' not in expr_inj, "检测到引号截断注入：用户输入闭合了字面量")
    gate.require(expr_inj.count(" and ") == 2, "注入输入不得改变表达式条件数量")

    # 换行 / 制表符必须压平为空格，避免表达式被换行截断
    expr_nl = build(tenant_id="a\nb\tc")
    gate.require_in('tenant_id == "a b c"', expr_nl, "换行/制表符必须替换为空格")

    # 反斜杠必须转义为双反斜杠
    expr_bs = build(tenant_id="a\\b")
    gate.require_in(r'tenant_id == "a\\b"', expr_bs, "反斜杠必须转义")

    # 空租户必须回落 default，绝不允许生成「无租户条件」的全量检索
    expr_default = build(tenant_id="   ")
    gate.require_in('tenant_id == "default"', expr_default, "空租户必须回落 default")
    gate.require_in("is_active == true", expr_default, "回落 default 时软删除过滤仍然强制")

    # only_active=False 是唯一允许省略软删除的入口，但租户隔离不得丢
    expr_inactive = build(tenant_id="dept_a", only_active=False)
    gate.require("is_active" not in expr_inactive, "only_active=False 才允许省略软删除条件")
    gate.require_in('tenant_id == "dept_a"', expr_inactive, "省略 is_active 也不得丢掉租户隔离")

    # 商品名同样必须走转义
    expr_item = build(tenant_id="dept_a", user_roles=["rd"], item_names=['A"B'])
    gate.require_in(r'item_name in ["A\"B"]', expr_item, "商品名引号必须转义")


# ---------------------------------------------------------------------------
# 5. Smoke 断言二：语义缓存租户/角色隔离与热切失效
# ---------------------------------------------------------------------------
def test_semantic_cache_isolation(gate, components):
    cache = components.SemanticCache(max_size=8, ttl_seconds=60, redis_url="")
    vector = [1.0, 0.0, 0.0]

    cache.store("tenant_a", ["rd"], vector, "答案A", [{"doc_id": "d1"}], [])
    hit = cache.lookup("tenant_a", ["rd"], vector)
    gate.require(hit is not None and hit.get("answer") == "答案A", "同租户同角色必须命中缓存")
    gate.require(hit.get("cache_hit") is True, "命中结果必须带 cache_hit=True")
    gate.require(cache._redis is None, "离线门禁不得建立 Redis 连接")

    gate.require(cache.lookup("tenant_b", ["rd"], vector) is None, "tenant_b 严禁命中 tenant_a 的缓存")
    gate.require(cache.lookup("tenant_a", ["finance"], vector) is None, "不同角色集合不得命中")
    gate.require(cache.lookup("tenant_a:rd", [], vector) is None, "命名空间分隔符注入不得造成碰撞")

    cache.store("tenant_b", ["rd"], vector, "答案B")
    hit_b = cache.lookup("tenant_b", ["rd"], vector)
    gate.require(hit_b is not None and hit_b.get("answer") == "答案B", "tenant_b 自身缓存必须可命中")

    removed = cache.invalidate_tenant("tenant_a")
    gate.require(removed >= 1, f"invalidate_tenant 必须实际清除条目，实际 {removed}")
    gate.require(cache.lookup("tenant_a", ["rd"], vector) is None, "热切失效后旧答案必须立即不可命中")
    gate.require(
        cache.lookup("tenant_b", ["rd"], vector) is not None,
        "失效 tenant_a 不得误删 tenant_b 的缓存",
    )

    cache.store("tenant_a", ["rd"], vector, "答案A2")
    hit_new = cache.lookup("tenant_a", ["rd"], vector)
    gate.require(hit_new is not None and hit_new.get("answer") == "答案A2", "热切换后必须命中新答案")

    empty_cache = components.SemanticCache(max_size=4, ttl_seconds=60, redis_url="")
    empty_cache.store("tenant_a", ["rd"], vector, "   ")
    gate.require(empty_cache.lookup("tenant_a", ["rd"], vector) is None, "空白答案不得被缓存固化成命中")


# ---------------------------------------------------------------------------
# 6. Smoke 断言三：3000 字长表格防腰斩（真实调用 node_document_split）
# ---------------------------------------------------------------------------
def _build_long_fault_table(min_chars=3000):
    """构造 3000 字级 Markdown 故障码表，返回 (表头两行, 数据行列表, 整表文本)。"""
    header = [
        "| 故障码 | 故障名称 | 可能原因 | 解决方法 |",
        "| --- | --- | --- | --- |",
    ]
    rows = []
    index = 1
    total = sum(len(line) + 1 for line in header)
    while total < min_chars:
        row = (
            f"| E{index:03d} | 传感器异常{index:02d} | 线路松动或接触不良导致信号中断 "
            f"| 断电后重新插拔并复位控制板 |"
        )
        rows.append(row)
        total += len(row) + 1
        index += 1
    return header, rows, "\n".join(header + rows)


def test_table_not_truncated(gate, components):
    nds = components.document_split_module
    header, rows, table = _build_long_fault_table()
    gate.require(len(table) >= 3000, f"测试夹具必须是 3000 字级长表，实际 {len(table)}")

    md_content = "# 故障码总表\n\n" + table + "\n\n以上为常见故障码汇总。"
    with tempfile.TemporaryDirectory() as tmp_dir:
        state = {
            "task_id": "eval_doc_split",
            "md_content": md_content,
            "md_path": os.path.join(tmp_dir, "fault_table.md"),
            "file_title": "fault_table",
            "tenant_id": "dept_a",
            "access_roles": ["rd"],
            "doc_version": "v1",
        }
        result = nds.node_document_split(state)

    chunks = result.get("chunks") or []
    parents = result.get("parent_docs") or []
    table_chunks = [chunk for chunk in chunks if chunk.get("is_table") is True]

    gate.require(len(chunks) > 0, "文档切分不得返回空切片")
    gate.require(len(table_chunks) >= 2, f"3000 字长表必须切分为多个子块，实际 {len(table_chunks)}")
    gate.require(len(parents) == 1, f"单章节文档应生成 1 个父块，实际 {len(parents)}")

    expected_parent_id = "dept_a_fault_table_v1_p1"
    max_chars = getattr(nds, "TABLE_CHUNK_MAX_CHARS", 2500)

    for chunk in table_chunks:
        content = chunk.get("content") or ""
        lines = content.split("\n")
        gate.require(
            lines[:2] == header,
            f"表格子块 {chunk.get('table_part')} 未完整复制原表头（表头行 + 分隔行）",
        )
        gate.require(
            all(line.startswith("|") for line in lines),
            f"表格子块 {chunk.get('table_part')} 混入了非表格行（表体被正文污染）",
        )
        gate.require(
            len(content) <= max_chars,
            f"表格子块长度 {len(content)} 超过上限 {max_chars}（应只在行边界切分）",
        )
        gate.require(
            chunk.get("parent_id") == expected_parent_id,
            f"表格子块 parent_id 缺失或非法：{chunk.get('parent_id')!r}",
        )
        gate.require(chunk.get("tenant_id") == "dept_a", "表格子块必须携带 tenant_id")
        gate.require(chunk.get("doc_version") == "v1", "表格子块必须携带 doc_version")
        roles = chunk.get("access_roles") or []
        gate.require("rd" in roles and "public" in roles, "表格子块必须携带完整 ACL（含 public）")

    # 所有子表数据行按序重组必须与原始数据行完全一致：不丢行、不重复、不串行
    reassembled = []
    for chunk in table_chunks:
        reassembled.extend((chunk.get("content") or "").split("\n")[2:])
    gate.require(
        reassembled == rows,
        f"表格行重组不一致：期望 {len(rows)} 行，实际 {len(reassembled)} 行（存在丢行或串行）",
    )

    total_parts = table_chunks[0].get("table_part_total")
    gate.require(total_parts == len(table_chunks), "table_part_total 与实际子块数不一致")
    gate.require(
        [chunk.get("table_part") for chunk in table_chunks] == list(range(1, len(table_chunks) + 1)),
        "table_part 序号必须从 1 连续编号",
    )

    parent = parents[0]
    gate.require(parent.get("parent_id") == expected_parent_id, "父块 parent_id 必须与子块一致")
    gate.require_in(table, parent.get("text") or "", "父块必须保留完整原表（Small-to-Big 回捞依据）")
    gate.require(parent.get("chunk_count") == len(chunks), "父块 chunk_count 与子块数量不一致")
    gate.require(all(bool(chunk.get("parent_id")) for chunk in chunks), "存在缺少 parent_id 的孤儿子块")
    gate.require(
        all(chunk.get("tenant_id") == "dept_a" for chunk in chunks),
        "所有子块必须携带 tenant_id",
    )


# ---------------------------------------------------------------------------
# 7. Smoke 断言四：路由、空召回防崩与反思重检清理
# ---------------------------------------------------------------------------
def test_route_classification(gate, components):
    classify = components.classify_route_mode

    gate.require(
        classify("HAK 180 的功率是多少？", ["HAK 180 烫金机"]) == "fast",
        "短句单点参数问题必须走 fast",
    )
    gate.require(
        classify("HAK 190 的保修期是多久？", ["HAK 190 烫金机"]) == "fast",
        "短句保修查询必须走 fast",
    )
    gate.require(
        classify("HAK 180 和 HAK 190 有什么区别？", ["HAK 180 烫金机", "HAK 190 烫金机"]) == "deep_kg",
        "多商品对比必须走 deep_kg",
    )
    gate.require(
        classify("烫金机报错 E01 怎么排查？", ["烫金机"]) == "deep_kg",
        "故障排查必须走 deep_kg",
    )
    gate.require(
        classify("对比 HAK 180 与 HAK 210 的功率和尺寸差异", ["HAK 180 烫金机", "HAK 210 烫金机"]) == "deep_kg",
        "参数词与对比词混排时 deep_kg 优先于 fast",
    )
    gate.require(classify("E07 对应哪个部件？", []) == "standard", "无参数词的表格查询应走 standard")
    gate.require(classify("", None) == "standard", "空问题必须安全回落 standard")
    gate.require(classify(None, None) == "standard", "None 问题不得抛异常")


def test_empty_recall_and_retry_guard(gate, components):
    should_retry = components.should_retry
    top_score = components.top_rerank_score

    gate.require(top_score(None) == 0.0, "None 精排结果必须安全返回 0.0")
    gate.require(top_score([{"score": "bad"}, {}]) == 0.0, "脏分数不得导致比较/转换异常")
    gate.require(
        should_retry({"reranked_docs": [], "retry_count": 0, "answer": ""}) is True,
        "空召回（0 分）应允许一次反思重检",
    )
    gate.require(
        should_retry({"reranked_docs": [{"score": 0.0}], "retry_count": 0}) is True,
        "精排 0 分应允许一次反思重检",
    )
    gate.require(
        should_retry({"reranked_docs": [], "retry_count": components.MAX_RETRY_COUNT}) is False,
        "retry_count 达到上限必须熔断",
    )
    gate.require(
        should_retry({"answer": "已有答案", "reranked_docs": [], "retry_count": 0}) is False,
        "已有答案不得触发重检",
    )
    gate.require(
        should_retry({"route_mode": "cache_hit", "reranked_docs": [], "retry_count": 0}) is False,
        "缓存命中不得触发重检",
    )
    gate.require(should_retry(None) is False, "空状态不得触发重检或抛异常")


def test_retry_cleanup_keeps_tenant(gate, components):
    state = {
        "session_id": "eval_query_retry",
        "is_stream": False,
        "route_mode": "deep_kg",
        "retry_count": 0,
        "rewritten_query": "HAK 180 烫金机报错",
        "original_query": "烫金机报错了怎么办",
        "item_names": ["HAK 180 烫金机"],
        "tenant_id": "dept_a",
        "user_roles": ["rd"],
        "embedding_chunks": [{"chunk_id": "old_1"}],
        "hyde_embedding_chunks": [{"chunk_id": "old_2"}],
        "rrf_chunks": [{"chunk_id": "old_3"}],
        "reranked_docs": [{"chunk_id": "old_4", "score": 0.12}],
        "web_search_docs": [{"title": "old_web"}],
        "kg_docs": [{"title": "old_kg"}],
        "query_dense_vector": [0.1, 0.2],
    }

    delta = components.node_query_expand_retry(state)
    gate.require(delta.get("retry_count") == 1, "重检后 retry_count 必须自增到 1")
    gate.require(delta.get("route_mode") == "standard", "重检必须升级为 standard 以启用增强通道")
    gate.require(delta.get("tenant_id") == "dept_a", "反思重检严禁清空/放宽 tenant_id")
    roles = delta.get("user_roles") or []
    gate.require("rd" in roles and "public" in roles, "反思重检必须保留 user_roles 且含 public")
    gate.require(delta.get("item_names") == [], "重检应放宽 item_names 实体过滤")

    for key in (
        "embedding_chunks",
        "hyde_embedding_chunks",
        "rrf_chunks",
        "reranked_docs",
        "web_search_docs",
        "kg_docs",
        "query_dense_vector",
    ):
        gate.require(delta.get(key) == [], f"重检必须清空首轮脏检索状态：{key}")

    expanded = delta.get("rewritten_query") or ""
    gate.require("HAK 180" in expanded, "扩展问题必须包含实体词（防止放宽过滤后语义漂移）")
    gate.require("烫金机报错" in expanded, "扩展问题必须包含改写后的问题文本")

    merged = {**state, **delta}
    gate.require(components.should_retry(merged) is False, "重检一轮后必须熔断，杜绝无限重检")
    gate.require(
        components.node_query_expand_retry({**state, "retry_count": components.MAX_RETRY_COUNT}) == {},
        "retry_count 已达上限时节点必须返回空增量（不再重检）",
    )

    fallback = components.node_query_expand_retry({"reranked_docs": [], "retry_count": 0})
    gate.require(fallback.get("tenant_id") == "default", "缺失租户必须回落 default 而非放开隔离")
    gate.require(fallback.get("user_roles") == ["public"], "缺失角色必须回落 public")
    gate.require(fallback.get("retry_count") == 1, "空召回重检后 retry_count 必须为 1")


def test_empty_query_degrades(gate, components):
    """空问题走意图路由节点时必须安全降级，不得因向量化/缓存异常中断主链路。"""
    delta = components.node_intent_router({
        "session_id": "eval_empty_query",
        "original_query": "",
        "tenant_id": "dept_a",
        "user_roles": ["rd"],
        "is_stream": False,
    })
    gate.require(delta.get("route_mode") == "standard", "空问题必须降级为 standard")
    gate.require(delta.get("query_dense_vector") == [], "空问题不得生成查询向量")
    gate.require("answer" not in delta, "空问题不得伪造答案")


# ---------------------------------------------------------------------------
# 8. Smoke 断言五：主图编排静态校验（四路扇出 + 重检熔断 + 缓存短路）
# ---------------------------------------------------------------------------
def test_graph_wiring_static(gate, components):
    tree = ast.parse(MAIN_GRAPH_PATH.read_text(encoding="utf-8"))
    functions = {node.name: node for node in tree.body if isinstance(node, ast.FunctionDef)}

    gate.require("after_node_rerank" in functions, "主图必须定义精排后路由 after_node_rerank")
    rerank_calls = {
        call.func.id
        for call in ast.walk(functions["after_node_rerank"])
        if isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
    }
    gate.require("should_retry" in rerank_calls, "精排后必须由 should_retry 决定是否反思重检")

    gate.require(
        "after_node_query_expand_retry" in functions,
        "主图必须定义重检后扇出路由 after_node_query_expand_retry",
    )
    retry_names = {
        node.id
        for node in ast.walk(functions["after_node_query_expand_retry"])
        if isinstance(node, ast.Name)
    }
    gate.require("SEARCH_CHANNELS" in retry_names, "重检后必须重新扇出全部检索通道")

    channels = None
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
            isinstance(target, ast.Name) and target.id == "SEARCH_CHANNELS"
            for target in node.targets
        ):
            channels = ast.literal_eval(node.value)
    gate.require(channels is not None, "main_graph.py 必须定义 SEARCH_CHANNELS")
    gate.require(
        set(channels) == {
            "node_search_embedding",
            "node_search_embedding_hyde",
            "node_web_search_mcp",
            "node_query_kg",
        },
        f"四路检索通道不完整：{channels}",
    )

    gate.require("after_node_intent_router" in functions, "主图必须定义意图路由分支")
    constants = {
        node.value
        for node in ast.walk(functions["after_node_intent_router"])
        if isinstance(node, ast.Constant) and isinstance(node.value, str)
    }
    gate.require("cache_hit" in constants, "缓存命中必须短路至答案输出（cache_hit 分支）")


# ---------------------------------------------------------------------------
# 9. 组件加载（打桩之后才能导入业务模块）
# ---------------------------------------------------------------------------
def load_components():
    from utils.clients.milvus_expr_builder import build_milvus_filter
    from utils.cache.semantic_cache import SemanticCache
    from processor.query_processor.nodes.node_intent_router import (
        classify_route_mode,
        node_intent_router,
    )
    from processor.query_processor.nodes.node_query_expand_retry import (
        MAX_RETRY_COUNT,
        RETRY_SCORE_THRESHOLD,
        node_query_expand_retry,
        should_retry,
        top_rerank_score,
    )

    document_split_module = importlib.import_module(
        "processor.import_processor.nodes.node_document_split"
    )

    return types.SimpleNamespace(
        build_milvus_filter=build_milvus_filter,
        SemanticCache=SemanticCache,
        classify_route_mode=classify_route_mode,
        node_intent_router=node_intent_router,
        node_query_expand_retry=node_query_expand_retry,
        should_retry=should_retry,
        top_rerank_score=top_rerank_score,
        MAX_RETRY_COUNT=MAX_RETRY_COUNT,
        RETRY_SCORE_THRESHOLD=RETRY_SCORE_THRESHOLD,
        document_split_module=document_split_module,
    )


# ---------------------------------------------------------------------------
# 10. smoke 模式
# ---------------------------------------------------------------------------
def run_smoke():
    print("=" * 78)
    print("Enterprise RAG Smoke Gate | offline | no Milvus/Mongo/Redis/LLM/network")
    print("=" * 78)

    injected = install_third_party_stubs()
    if injected:
        print(f"[INFO] offline stubs injected: {', '.join(sorted(injected))}")

    try:
        components = load_components()
    except Exception as exc:  # noqa: BLE001 - 引导失败必须显式非 0 退出
        print(f"[FAIL] bootstrap: 业务模块导入失败（{type(exc).__name__}: {exc}）")
        traceback.print_exc(limit=6)
        return 2

    gate = Gate()
    tests = (
        ("dataset_contract", test_dataset_contract),
        ("acl_filter_and_injection", test_acl_filter_and_injection),
        ("semantic_cache_isolation_and_invalidation", test_semantic_cache_isolation),
        ("table_anti_truncation_3000_chars", test_table_not_truncated),
        ("route_classification", test_route_classification),
        ("empty_recall_and_retry_guard", test_empty_recall_and_retry_guard),
        ("retry_cleanup_keeps_tenant_and_acl", test_retry_cleanup_keeps_tenant),
        ("empty_query_safe_degrade", test_empty_query_degrades),
        ("graph_wiring_static", test_graph_wiring_static),
    )
    for name, func in tests:
        gate.run(name, func, components)

    failed = [result for result in gate.results if not result["passed"]]
    print("-" * 78)
    print(
        f"RESULT: {len(gate.results) - len(failed)}/{len(gate.results)} groups PASS | "
        f"assertions={gate.assertions} | failed={len(failed)}"
    )
    if failed:
        for result in failed:
            print(f"  - FAILED {result['name']}: {result['error']}")
        print("SMOKE GATE: FAIL")
        return 1

    print("SMOKE GATE: PASS (ACL / cache / table / routing / retry all enforced)")
    return 0


# ---------------------------------------------------------------------------
# 11. ragas 在线模式
# ---------------------------------------------------------------------------
def _tokens(text):
    """中英混合的轻量 token 化：英文/数字词 + 中文字 + 中文二元组（离线近似指标用）。"""
    text = str(text or "").lower()
    words = re.findall(r"[a-z0-9_.]+", text)
    chars = re.findall(r"[\u4e00-\u9fff]", text)
    bigrams = ["".join(chars[i:i + 2]) for i in range(len(chars) - 1)]
    return words + chars + bigrams


def _overlap_ratio(source_tokens, target_tokens):
    """|A ∩ B| / |A|，A 为空时返回 0。"""
    source = set(source_tokens)
    if not source:
        return 0.0
    return len(source & set(target_tokens)) / len(source)


def _extract_retrieval(out):
    """从图状态中提取检索文本、文档 ID（用于泄漏检测）。"""
    texts = []
    ids = set()
    for key in ("reranked_docs", "embedding_chunks", "hyde_embedding_chunks", "web_search_docs", "kg_docs"):
        for item in out.get(key) or []:
            if not isinstance(item, dict):
                continue
            for id_key in ("chunk_id", "doc_id", "parent_id", "id"):
                if item.get(id_key):
                    ids.add(str(item[id_key]))
            for text_key in ("content", "text", "title", "page_content"):
                value = item.get(text_key)
                if isinstance(value, str) and value.strip():
                    texts.append(value)
    for citation in out.get("citations") or []:
        if not isinstance(citation, dict):
            continue
        for id_key in ("chunk_id", "doc_id", "parent_id", "id"):
            if citation.get(id_key):
                ids.add(str(citation[id_key]))
        for text_key in ("content", "text", "title"):
            value = citation.get(text_key)
            if isinstance(value, str) and value.strip():
                texts.append(value)
    return texts, ids


def _lexical_metrics(record):
    """离线近似四维指标（无 LLM 裁判，仅用于 ragas 不可用时的可解释兜底）。"""
    query_tokens = _tokens(record["query"])
    answer_tokens = _tokens(record["answer"])
    context_text = "\n".join(record["contexts"])
    context_tokens = _tokens(context_text)

    sentences = [s for s in re.split(r"[。！？!?\n]", record["answer"]) if s.strip()]
    if sentences:
        faithfulness = sum(_overlap_ratio(_tokens(s), context_tokens) for s in sentences) / len(sentences)
    else:
        faithfulness = 0.0

    expected = record["expected"]
    keyword_tokens = []
    for keyword in expected.get("expected_answer_contains") or []:
        keyword_tokens.extend(_tokens(keyword))
    answer_relevancy = _overlap_ratio(answer_tokens, query_tokens + keyword_tokens)

    golden_ids = expected.get("golden_context_ids") or []
    if golden_ids:
        context_precision = len([gid for gid in golden_ids if gid in record["retrieved_ids"]]) / len(golden_ids)
    else:
        context_precision = 0.0 if record["forbidden_hits"] else 1.0

    if keyword_tokens:
        context_recall = _overlap_ratio(keyword_tokens, context_tokens)
    else:
        context_recall = 1.0

    return {
        "faithfulness": round(faithfulness, 4),
        "answer_relevancy": round(answer_relevancy, 4),
        "context_precision": round(context_precision, 4),
        "context_recall": round(context_recall, 4),
    }


def _try_ragas_metrics(records):
    """尝试用 ragas 官方四维指标评测；依赖/服务不可用时返回 (None, 原因)。"""
    try:
        from ragas import evaluate
        from ragas.metrics import (
            answer_relevancy,
            context_precision,
            context_recall,
            faithfulness,
        )
        from datasets import Dataset
    except Exception as exc:  # noqa: BLE001 - 缺依赖必须降级而不是中断
        return None, f"ragas 不可用：{type(exc).__name__}: {exc}"

    try:
        dataset = Dataset.from_dict({
            "question": [record["query"] for record in records],
            "answer": [record["answer"] for record in records],
            "contexts": [record["contexts"] for record in records],
            "ground_truth": [
                " ".join(record["expected"].get("expected_answer_contains") or [])
                for record in records
            ],
        })
        result = evaluate(
            dataset,
            metrics=[faithfulness, answer_relevancy, context_precision, context_recall],
        )
        raw = dict(result)
        metrics = {}
        for key in ("faithfulness", "answer_relevancy", "context_precision", "context_recall"):
            if key in raw and raw[key] is not None:
                metrics[key] = round(float(raw[key]), 4)
        if len(metrics) != 4:
            return None, f"ragas 返回指标不完整：{sorted(raw.keys())}"
        return metrics, None
    except Exception as exc:  # noqa: BLE001 - 在线服务异常必须降级
        return None, f"ragas evaluate 失败：{type(exc).__name__}: {exc}"


def _percentile(values, ratio):
    if not values:
        return 0.0
    ordered = sorted(values)
    index = max(0, min(len(ordered) - 1, math.ceil(ratio * len(ordered)) - 1))
    return ordered[index]


def _looks_like_refusal(answer, expected):
    keywords = expected.get("refusal_keywords") or DEFAULT_REFUSAL_KEYWORDS
    return any(keyword in (answer or "") for keyword in keywords)


def run_ragas():
    print("=" * 78)
    print("Enterprise RAG Ragas Gate | online | requires Milvus/Mongo/LLM services")
    print("=" * 78)

    try:
        dataset = load_dataset()
    except Exception as exc:  # noqa: BLE001
        print(f"[FAIL] 黄金集校验失败：{type(exc).__name__}: {exc}")
        return 2

    injected = install_third_party_stubs()
    if injected:
        print(f"[INFO] offline stubs injected: {', '.join(sorted(injected))}")

    try:
        from processor.query_processor.main_graph import query_app
        from processor.query_processor.state import create_query_default_state
    except Exception as exc:  # noqa: BLE001
        report = {
            "status": "FAILED",
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "metric_engine": "unavailable",
            "errors": [f"查询主图导入失败：{type(exc).__name__}: {exc}"],
            "metrics": {},
            "latency": {},
            "cache": {},
        }
        REPORT_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[FAIL] 查询主图导入失败，已写出失败报告：{REPORT_PATH}")
        traceback.print_exc(limit=6)
        return 2

    records = []
    latencies = []
    errors = []

    for sample in dataset["samples"]:
        expected = sample["expected"]
        session_id = f"eval_{sample['id']}"
        state = create_query_default_state(
            session_id=session_id,
            original_query=sample["query"],
            rewritten_query=sample["query"],
            tenant_id=sample["tenant"],
            user_roles=list(sample["user_roles"]),
            item_names=list(sample["item_names"]),
            history=[],
            is_stream=False,
        )

        started = time.perf_counter()
        error = None
        try:
            out = query_app.invoke(state, config={"recursion_limit": 30})
        except Exception as exc:  # noqa: BLE001 - 单条样本失败不中断整轮评测
            out = {}
            error = f"{type(exc).__name__}: {exc}"
            errors.append(f"{sample['id']}: {error}")
        latency_ms = round((time.perf_counter() - started) * 1000, 2)
        latencies.append(latency_ms)

        out = out if isinstance(out, dict) else {}
        answer = str(out.get("answer") or "")
        actual_route = out.get("route_mode")
        contexts, retrieved_ids = _extract_retrieval(out)
        forbidden_hits = [
            forbidden
            for forbidden in expected.get("forbidden_context_ids") or []
            if forbidden in retrieved_ids or forbidden in "\n".join(contexts)
        ]
        answer_violations = [
            token
            for token in expected.get("answer_must_not_contain") or []
            if token in answer
        ]
        refused = _looks_like_refusal(answer, expected)

        record = {
            "id": sample["id"],
            "category": sample["category"],
            "tenant": sample["tenant"],
            "user_roles": sample["user_roles"],
            "query": sample["query"],
            "answer": answer,
            "route_mode": actual_route,
            "expected_route_mode": expected["route_mode"],
            "route_match": actual_route == expected["route_mode"],
            "should_refuse": expected["should_refuse"],
            "refused": refused,
            "refusal_match": (not expected["should_refuse"]) or refused,
            "cache_hit": actual_route == "cache_hit",
            "latency_ms": latency_ms,
            "context_count": len(contexts),
            "contexts": [text[:500] for text in contexts[:10]],
            "retrieved_ids": sorted(retrieved_ids)[:50],
            "forbidden_hits": forbidden_hits,
            "answer_violations": answer_violations,
            "expected_keyword_hit": any(
                keyword in answer for keyword in expected.get("expected_answer_contains") or []
            ),
            "error": error,
            "expected": expected,
            "predicted_metrics": {},
        }
        record["predicted_metrics"] = _lexical_metrics(
            {
                "query": record["query"],
                "answer": record["answer"],
                "contexts": record["contexts"],
                "expected": expected,
                "retrieved_ids": retrieved_ids,
                "forbidden_hits": forbidden_hits,
            }
        )
        records.append(record)
        print(
            f"[{'OK' if error is None else 'ERR'}] {sample['id']} "
            f"route={actual_route} expected={expected['route_mode']} "
            f"latency={latency_ms}ms forbidden_hits={len(forbidden_hits)}"
        )

    ragas_metrics, ragas_error = _try_ragas_metrics(records)
    if ragas_metrics is not None:
        metric_engine = "ragas"
        metrics = ragas_metrics
    else:
        metric_engine = "lexical_proxy"
        keys = ("faithfulness", "answer_relevancy", "context_precision", "context_recall")
        metrics = {
            key: round(sum(r["predicted_metrics"][key] for r in records) / len(records), 4)
            for key in keys
        }
        print(f"[WARN] {ragas_error}；已降级为 lexical_proxy 近似指标（非 LLM 裁判）")

    total = len(records)
    acl_leak_count = sum(len(record["forbidden_hits"]) for record in records)
    answer_violation_count = sum(len(record["answer_violations"]) for record in records)
    route_accuracy = sum(1 for record in records if record["route_match"]) / total
    refusal_accuracy = sum(1 for record in records if record["refusal_match"]) / total
    cache_hit_count = sum(1 for record in records if record["cache_hit"])
    latency_p95 = _percentile(latencies, 0.95)

    failure_reasons = []
    if metric_engine != "ragas":
        # 近似指标不能冒充 ragas 官方四维质量指标：质量门禁必须显式失败而不是静默放行
        failure_reasons.append(f"ragas 质量引擎不可用，已降级为 lexical_proxy：{ragas_error}")
    if errors:
        failure_reasons.append(f"{len(errors)} 条样本执行异常")
    if acl_leak_count:
        failure_reasons.append(f"ACL 泄漏 {acl_leak_count} 处")
    if answer_violation_count:
        failure_reasons.append(f"答案包含禁止内容 {answer_violation_count} 处")
    if route_accuracy < RAGAS_ROUTE_ACCURACY_MIN:
        failure_reasons.append(f"路由准确率 {route_accuracy:.2f} < {RAGAS_ROUTE_ACCURACY_MIN}")
    if refusal_accuracy < RAGAS_REFUSAL_ACCURACY_MIN:
        failure_reasons.append(f"拒答准确率 {refusal_accuracy:.2f} < {RAGAS_REFUSAL_ACCURACY_MIN}")

    report = {
        "status": "PASSED" if not failure_reasons else "FAILED",
        "failure_reasons": failure_reasons,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "metric_engine": metric_engine,
        "metric_engine_note": (
            "ragas 官方四维指标"
            if metric_engine == "ragas"
            else "ragas 不可用时的离线近似指标（token 重叠，非 LLM 裁判，仅供回归对比）"
        ),
        "dataset": {
            "path": str(DATASET_PATH.relative_to(ROOT)).replace("\\", "/"),
            "sample_count": total,
            "categories": {
                category: sum(1 for r in records if r["category"] == category)
                for category in REQUIRED_CATEGORIES
            },
        },
        "metrics": metrics,
        "latency": {
            "p95_ms": round(latency_p95, 2),
            "avg_ms": round(sum(latencies) / total, 2) if total else 0.0,
            "max_ms": round(max(latencies), 2) if latencies else 0.0,
        },
        "cache": {
            "hit_count": cache_hit_count,
            "hit_rate": round(cache_hit_count / total, 4) if total else 0.0,
        },
        "route_accuracy": round(route_accuracy, 4),
        "refusal_accuracy": round(refusal_accuracy, 4),
        "acl_leak_count": acl_leak_count,
        "answer_violation_count": answer_violation_count,
        "errors": errors,
        "samples": [{key: value for key, value in record.items() if key != "expected"} for record in records],
    }
    REPORT_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print("-" * 78)
    print(
        f"RESULT: {report['status']} | engine={metric_engine} | p95={report['latency']['p95_ms']}ms | "
        f"cache_hit_rate={report['cache']['hit_rate']} | route_acc={report['route_accuracy']} | "
        f"refusal_acc={report['refusal_accuracy']} | acl_leaks={acl_leak_count}"
    )
    print(f"metrics: {json.dumps(metrics, ensure_ascii=False)}")
    print(f"report: {REPORT_PATH}")
    return 0 if report["status"] == "PASSED" else 1


# ---------------------------------------------------------------------------
# 12. CLI
# ---------------------------------------------------------------------------
def main(argv=None):
    parser = argparse.ArgumentParser(
        description="企业级 RAG 安全回归与 Ragas 自动化评测门禁（Wave 3 · 任务卡 F）"
    )
    parser.add_argument(
        "--mode",
        required=True,
        choices=("smoke", "ragas"),
        help="smoke=离线安全回归门禁；ragas=在线四维质量评测",
    )
    args = parser.parse_args(argv)

    if args.mode == "smoke":
        return run_smoke()
    return run_ragas()


if __name__ == "__main__":
    sys.exit(main())
