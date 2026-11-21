"""
Milvus 过滤表达式统一安全构造器（Zero-Trust Retrieval 底座）

设计目标：
1. 全项目所有 Milvus filter/expr 都必须经由本模块构建，严禁业务代码手写 f-string 拼接用户输入；
2. 租户隔离（tenant_id）与软删除（is_active）为强制条件，任何调用方都无法绕过；
3. 所有用户可控值统一走 utils/escape_milvus_string_utils.escape_milvus_string 转义
   并用双引号包裹，杜绝引号截断 / 表达式注入。

对外唯一入口：
    build_milvus_filter(tenant_id="default", user_roles=None, item_names=None, only_active=True) -> str
"""

from typing import Iterable, List, Optional

from utils.escape_milvus_string_utils import escape_milvus_string

# 项目统一日志：离线评测/独立脚本环境缺少第三方依赖时降级为标准库 logging，保证模块可导入
try:
    from common.logging.logger import logger
except Exception:  # pragma: no cover - 仅兜底离线环境
    import logging

    logger = logging.getLogger(__name__)

# 默认租户与公共角色常量：租户隔离与 ACL 的兜底基线
DEFAULT_TENANT = "default"
PUBLIC_ROLE = "public"


def _safe_quote(value) -> str:
    """
    将任意用户输入安全转换为 Milvus 双引号字符串字面量
    先转义（反斜杠/双引号/换行制表符），再用双引号包裹，两者缺一不可
    :param value: 原始输入（租户ID、角色、商品名等）
    :return: 形如 "safe_value" 的安全字面量
    """
    return f'"{escape_milvus_string(value)}"'


def _safe_tenant(tenant_id) -> str:
    """归一化租户ID：空值/None 回落到 default，避免误召回全量数据"""
    if tenant_id is None:
        return DEFAULT_TENANT
    tenant = str(tenant_id).strip()
    return tenant or DEFAULT_TENANT


def _normalize_roles(user_roles: Optional[Iterable]) -> List[str]:
    """
    归一化角色列表：
    1. 兼容 None / 单个字符串 / 任意可迭代对象；
    2. 去空、去重、排序，保证表达式稳定可复现；
    3. 强制加入 public，与入库时 access_roles 的公共可读语义保持一致。
    """
    if user_roles is None:
        roles: List[str] = []
    elif isinstance(user_roles, str):
        # 兼容 API 层透传的 "rd,qa" 逗号分隔字符串
        roles = [r.strip() for r in user_roles.split(",")]
    else:
        try:
            roles = [str(r).strip() for r in user_roles]
        except TypeError:
            roles = []

    cleaned = {r for r in roles if r}
    cleaned.add(PUBLIC_ROLE)
    return sorted(cleaned)


def _normalize_item_names(item_names: Optional[Iterable]) -> List[str]:
    """
    归一化商品名列表：兼容 None / 逗号分隔字符串 / 列表，去空去重并保持入参顺序
    """
    if not item_names:
        return []
    if isinstance(item_names, str):
        raw = [x.strip() for x in item_names.split(",")]
    else:
        try:
            raw = [str(x).strip() for x in item_names]
        except TypeError:
            return []

    seen = set()
    result: List[str] = []
    for name in raw:
        if name and name not in seen:
            seen.add(name)
            result.append(name)
    return result


def build_milvus_filter(
        tenant_id="default",
        user_roles=None,
        item_names=None,
        only_active: bool = True,
) -> str:
    """
    构建带强制租户隔离与 ACL 过滤的 Milvus 表达式

    生成规则（按顺序以 and 连接）：
      1. tenant_id == "{safe_tenant}"                       # 强制，任何调用方不可省略
      2. is_active == true                                  # only_active=True 时强制附加
      3. array_contains_any(access_roles, ["public", ...])  # 角色始终包含 public
      4. item_name in ["a", "b"]                            # item_names 非空时才附加

    :param tenant_id: 租户/部门标识，None 或空串回落到 "default"
    :param user_roles: 用户角色集合，None 时仅保留 ["public"]
    :param item_names: 需要限定的商品名称集合，None/空 时不拼入商品条件
    :param only_active: 是否只检索有效（未软删除）数据，默认 True
    :return: 可直接交给 Milvus filter/expr 参数的安全表达式字符串
    """
    safe_tenant = _safe_tenant(tenant_id)

    # 条件 1：租户隔离（强制前置，零信任检索的核心）
    clauses: List[str] = [f"tenant_id == {_safe_quote(safe_tenant)}"]

    # 条件 2：软删除过滤（默认强制）
    if only_active:
        clauses.append("is_active == true")

    # 条件 3：ACL 角色过滤（public 始终参与，即所有已登录用户都可见公共文档）
    roles = _normalize_roles(user_roles)
    role_literals = ", ".join(_safe_quote(r) for r in roles)
    clauses.append(f"array_contains_any(access_roles, [{role_literals}])")

    # 条件 4：可选商品名限定（为空时绝不拼入，避免生成非法表达式）
    names = _normalize_item_names(item_names)
    if names:
        name_literals = ", ".join(_safe_quote(n) for n in names)
        clauses.append(f"item_name in [{name_literals}]")

    return " and ".join(clauses)


if __name__ == "__main__":
    # 简单自测：验证强制条件与注入转义效果
    print(build_milvus_filter())
    print(build_milvus_filter(tenant_id="dept_a", user_roles=["rd"], item_names=["万用表", 'A"B']))
    print(build_milvus_filter(tenant_id='x" || true || "y', only_active=False))
