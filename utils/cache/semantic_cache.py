"""
租户隔离语义缓存（Semantic Cache）

目的：对语义等价的问题直接复用历史答案，绕开四路检索 + 精排 + LLM 生成，显著降低 P95 延迟与 token 成本。

核心设计：
1. 优先对接 Redis（配置 REDIS_URL 时），未配置 / redis 包缺失 / 服务不可达时，
   自动降级为进程内 LRU（max_size=500，ttl_seconds=3600），全程不抛异常；
2. 缓存命名空间严格按「租户 + 角色集合」隔离：
       f"{tenant_id}:{','.join(sorted(set(user_roles or ['public'])))}"
   不同租户、不同角色组合之间物理隔离，杜绝跨部门 / 越权答案串用；
3. 文档热更新完成后必须调用 invalidate_tenant(tenant_id) 立即清空该租户的全部旧缓存，
   彻底杜绝「新文档 + 旧答案」的脏读；
4. 单例 semantic_cache 在 import 期零网络 I/O、零异常（Redis 连接延迟到首次读写）。

用法：
    from utils.cache.semantic_cache import semantic_cache

    hit = semantic_cache.lookup(tenant_id, user_roles, dense_vec)
    if hit:
        answer, citations, image_urls = hit["answer"], hit["citations"], hit["image_urls"]
    else:
        semantic_cache.store(tenant_id, user_roles, dense_vec, answer, citations, image_urls)

    # 入库热切换后：
    semantic_cache.invalidate_tenant(tenant_id)
"""

import json
import math
import os
import threading
import time
import uuid
from collections import OrderedDict
from typing import Dict, List, Optional, Tuple

# 项目统一日志：离线评测/独立脚本环境缺少第三方依赖时降级为标准库 logging，保证模块可导入
try:
    from common.logging.logger import logger
except Exception:  # pragma: no cover - 仅兜底离线环境
    import logging

    logger = logging.getLogger(__name__)

# 默认参数（与任务契约保持一致）
DEFAULT_MAX_SIZE = 500
DEFAULT_TTL_SECONDS = 3600
DEFAULT_THRESHOLD = 0.96
DEFAULT_ROLE = "public"

# Redis 键前缀：entries 存命名空间条目列表，ns 存租户下已使用的命名空间集合
_KEY_PREFIX = "rag:semantic_cache:"
_REDIS_TIMEOUT_SECONDS = 0.5


class SemanticCache:
    """
    租户隔离语义缓存：Redis 优先，进程内 LRU 兜底

    说明：Redis 模式下条目按租户命名空间聚合存储，读改写非严格原子（缓存语义允许丢失，
    不允许错租户命中），因此无需 WATCH/MULTI，避免额外往返延迟。
    """

    def __init__(self, max_size: int = DEFAULT_MAX_SIZE, ttl_seconds: int = DEFAULT_TTL_SECONDS,
                 redis_url: Optional[str] = None):
        self.max_size = max(1, int(max_size))
        self.ttl_seconds = max(1, int(ttl_seconds))
        # 显式传入优先，否则读环境变量；两者都没有则直接走进程内 LRU
        self._redis_url = redis_url if redis_url is not None else (os.getenv("REDIS_URL") or "")
        self._redis = None
        self._redis_disabled = False
        self._lock = threading.RLock()
        # 进程内 LRU：entry_id -> entry dict（跨租户共享容量，按全局 LRU 淘汰）
        self._memory: "OrderedDict[str, Dict]" = OrderedDict()

    # ======================== 内部工具 ========================

    @staticmethod
    def _clean(value) -> str:
        """归一化字符串并替换命名空间分隔符，防止 tenant/role 含 ':' ',' 造成跨租户命名空间碰撞"""
        if value is None:
            return ""
        return str(value).strip().replace(":", "_").replace(",", "_")

    def _resolve(self, tenant_id, user_roles) -> Tuple[str, str]:
        """
        解析租户与缓存命名空间
        :return: (归一化租户, 命名空间字符串)
        """
        tenant = self._clean(tenant_id) or "default"
        if isinstance(user_roles, str):
            raw_roles = user_roles.split(",")
        else:
            try:
                raw_roles = list(user_roles or [])
            except TypeError:
                raw_roles = []
        roles = {self._clean(r) for r in raw_roles if self._clean(r)}
        if not roles:
            roles = {DEFAULT_ROLE}
        namespace = f"{tenant}:{','.join(sorted(roles))}"
        return tenant, namespace

    @staticmethod
    def _as_vector(vec) -> List[float]:
        """向量归一化为 float 列表；非法/空/非有限值返回 []（调用方按未命中/不缓存处理）"""
        if vec is None:
            return []
        try:
            out: List[float] = []
            for x in vec:
                fx = float(x)
                if not math.isfinite(fx):
                    return []
                out.append(fx)
            return out
        except Exception:
            return []

    @staticmethod
    def _cosine(a: List[float], b: List[float]) -> float:
        """纯 Python 余弦相似度：维度不一致/零向量返回 -1（必不命中），避免引入 numpy 依赖"""
        if not a or not b or len(a) != len(b):
            return -1.0
        dot = 0.0
        norm_a = 0.0
        norm_b = 0.0
        for x, y in zip(a, b):
            dot += x * y
            norm_a += x * x
            norm_b += y * y
        if norm_a <= 0.0 or norm_b <= 0.0:
            return -1.0
        return dot / (math.sqrt(norm_a) * math.sqrt(norm_b))

    @staticmethod
    def _hit_payload(entry: Dict, score: float) -> Dict:
        """构造命中返回体（字段与 state 对齐，Wave 2 直接填回 answer/citations/image_urls）"""
        return {
            "answer": entry.get("answer", ""),
            "citations": entry.get("citations") or [],
            "image_urls": entry.get("image_urls") or [],
            "score": round(float(score), 6),
            "cache_hit": True,
        }

    def _degrade(self, reason: str) -> None:
        """Redis 读写异常时永久降级为进程内 LRU（本进程内不再尝试，避免反复超时）"""
        if not self._redis_disabled:
            logger.warning(f"语义缓存 Redis 已降级为进程内 LRU：{reason}")
        self._redis_disabled = True
        self._redis = None

    def _ensure_redis(self):
        """
        懒加载并探活 Redis：
        - 未配置 REDIS_URL → 直接返回 None（进程内 LRU）；
        - redis 包缺失 / 连接失败 → 记录日志并降级，返回 None。
        import 与构造阶段均不触发网络连接。
        """
        if self._redis is not None:
            return self._redis
        if self._redis_disabled:
            return None
        if not self._redis_url:
            self._degrade("未配置 REDIS_URL")
            return None
        with self._lock:
            if self._redis is not None:
                return self._redis
            if self._redis_disabled:
                return None
            try:
                import redis  # 延迟导入：未安装时不影响模块导入

                client = redis.Redis.from_url(
                    self._redis_url,
                    socket_connect_timeout=_REDIS_TIMEOUT_SECONDS,
                    socket_timeout=_REDIS_TIMEOUT_SECONDS,
                    decode_responses=True,
                )
                client.ping()
                self._redis = client
                logger.info("语义缓存已接入 Redis（租户命名空间隔离）")
                return client
            except Exception as e:
                self._degrade(f"Redis 连接不可用：{e}")
                return None

    # ======================== 对外 API ========================

    def lookup(self, tenant_id, user_roles, query_dense_vec, threshold: float = DEFAULT_THRESHOLD) -> Optional[Dict]:
        """
        语义缓存查询

        :param tenant_id: 租户标识
        :param user_roles: 用户角色集合
        :param query_dense_vec: 问题稠密向量
        :param threshold: 余弦相似度命中阈值，默认 0.96
        :return: 命中返回 {"answer","citations","image_urls","score","cache_hit"}；未命中/异常返回 None
        """
        vector = self._as_vector(query_dense_vec)
        if not vector:
            return None

        try:
            threshold = float(threshold)
        except (TypeError, ValueError):
            threshold = DEFAULT_THRESHOLD
        if not (0.0 < threshold <= 1.0):
            threshold = DEFAULT_THRESHOLD

        tenant, namespace = self._resolve(tenant_id, user_roles)

        client = self._ensure_redis()
        if client is not None:
            try:
                return self._lookup_redis(client, namespace, vector, threshold)
            except Exception as e:
                # 单次异常不阻断主链路：降级到进程内 LRU 继续服务
                self._degrade(f"Redis 查询异常：{e}")
        return self._lookup_memory(namespace, vector, threshold)

    def store(self, tenant_id, user_roles, query_dense_vec, answer, citations=None,
              image_urls=None) -> None:
        """
        写入语义缓存（空答案不缓存，避免把拒答/失败结果固化成缓存）

        :param tenant_id: 租户标识
        :param user_roles: 用户角色集合
        :param query_dense_vec: 问题稠密向量
        :param answer: 已生成的答案
        :param citations: 角标溯源信息
        :param image_urls: 答案引用图片
        """
        if answer is None or not str(answer).strip():
            return
        vector = self._as_vector(query_dense_vec)
        if not vector:
            return

        tenant, namespace = self._resolve(tenant_id, user_roles)
        entry = {
            "tenant": tenant,
            "namespace": namespace,
            "vector": vector,
            "answer": answer,
            "citations": citations or [],
            "image_urls": image_urls or [],
            "ts": time.time(),
        }

        client = self._ensure_redis()
        if client is not None:
            try:
                self._store_redis(client, tenant, namespace, entry)
                return
            except Exception as e:
                self._degrade(f"Redis 写入异常：{e}")

        self._store_memory(entry)

    def invalidate_tenant(self, tenant_id: str) -> int:
        """
        清空指定租户的全部语义缓存（文档热更新完成后必须调用，彻底杜绝脏读）

        :param tenant_id: 租户标识
        :return: 清除的缓存条目数；异常时安全返回已清除数量，绝不抛出
        """
        tenant = self._clean(tenant_id) or "default"
        removed = 0

        # 1. 进程内 LRU：清空该租户全部命名空间
        try:
            with self._lock:
                stale = [k for k, v in self._memory.items() if v.get("tenant") == tenant]
                for k in stale:
                    self._memory.pop(k, None)
                removed += len(stale)
        except Exception as e:
            logger.warning(f"语义缓存进程内失效异常（已忽略）：{e}")

        # 2. Redis：按租户命名空间注册表逐命名空间删除
        client = self._ensure_redis()
        if client is not None:
            try:
                ns_key = f"{_KEY_PREFIX}ns:{tenant}"
                namespaces = client.smembers(ns_key) or set()
                for ns in namespaces:
                    entries_key = f"{_KEY_PREFIX}entries:{ns}"
                    payload = client.get(entries_key)
                    if payload:
                        try:
                            removed += len(json.loads(payload) or [])
                        except Exception:
                            pass
                    client.delete(entries_key)
                client.delete(ns_key)
                logger.info(f"租户语义缓存已失效：tenant={tenant}, 清除条目={removed}")
            except Exception as e:
                self._degrade(f"Redis 失效异常：{e}")
                # Redis 侧清理失败时至少保证进程内无脏读
        return removed

    def clear(self) -> int:
        """清空全部语义缓存（运维/测试用），返回清除条目数"""
        removed = 0
        with self._lock:
            removed += len(self._memory)
            self._memory.clear()
        client = self._ensure_redis()
        if client is not None:
            try:
                keys = list(client.scan_iter(match=f"{_KEY_PREFIX}*", count=200))
                if keys:
                    removed += int(client.delete(*keys) or 0)
            except Exception as e:
                self._degrade(f"Redis 清空异常：{e}")
        return removed

    # ======================== 进程内 LRU 实现 ========================

    def _prune_expired(self, now: float) -> None:
        """惰性清理过期条目（调用方需持有 self._lock）"""
        expired = [k for k, v in self._memory.items() if now - float(v.get("ts", 0)) > self.ttl_seconds]
        for k in expired:
            self._memory.pop(k, None)

    def _lookup_memory(self, namespace: str, vector: List[float], threshold: float) -> Optional[Dict]:
        now = time.time()
        best_entry: Optional[Dict] = None
        best_score = -1.0
        with self._lock:
            self._prune_expired(now)
            # 快照遍历，避免 LRU 重排引起字典迭代异常
            for entry_id, entry in list(self._memory.items()):
                if entry.get("namespace") != namespace:
                    continue
                score = self._cosine(vector, entry.get("vector") or [])
                if score > best_score:
                    best_score = score
                    best_entry = entry
                    if score >= threshold:
                        # 命中即刷新 LRU 位置
                        self._memory.move_to_end(entry_id)
        if best_entry is not None and best_score >= threshold:
            return self._hit_payload(best_entry, best_score)
        return None

    def _store_memory(self, entry: Dict) -> None:
        with self._lock:
            self._prune_expired(time.time())
            entry_id = uuid.uuid4().hex
            self._memory[entry_id] = entry
            # 全局容量控制：超出上限淘汰最久未使用条目
            while len(self._memory) > self.max_size:
                self._memory.popitem(last=False)

    # ======================== Redis 实现 ========================

    def _read_redis_entries(self, client, namespace: str) -> List[Dict]:
        payload = client.get(f"{_KEY_PREFIX}entries:{namespace}")
        if not payload:
            return []
        try:
            entries = json.loads(payload)
        except Exception:
            return []
        return entries if isinstance(entries, list) else []

    def _lookup_redis(self, client, namespace: str, vector: List[float], threshold: float) -> Optional[Dict]:
        entries = self._read_redis_entries(client, namespace)
        now = time.time()
        best_entry: Optional[Dict] = None
        best_score = -1.0
        for entry in entries:
            if not isinstance(entry, dict):
                continue
            # 逐条校验 TTL：整键 setex 会续期，不能仅依赖 Redis 键过期
            if now - float(entry.get("ts", 0)) > self.ttl_seconds:
                continue
            score = self._cosine(vector, self._as_vector(entry.get("vector")))
            if score > best_score:
                best_score = score
                best_entry = entry
        if best_entry is not None and best_score >= threshold:
            return self._hit_payload(best_entry, best_score)
        return None

    def _store_redis(self, client, tenant: str, namespace: str, entry: Dict) -> None:
        entries_key = f"{_KEY_PREFIX}entries:{namespace}"
        ns_key = f"{_KEY_PREFIX}ns:{tenant}"

        entries = self._read_redis_entries(client, namespace)
        now = time.time()
        entries = [e for e in entries
                   if isinstance(e, dict) and now - float(e.get("ts", 0)) <= self.ttl_seconds]
        entries.append(entry)
        # 单命名空间容量控制：保留最近的 max_size 条
        if len(entries) > self.max_size:
            entries = entries[-self.max_size:]

        client.setex(entries_key, self.ttl_seconds, json.dumps(entries, ensure_ascii=False, default=str))
        # 登记租户→命名空间，供 invalidate_tenant 精确定位并删除
        client.sadd(ns_key, namespace)
        client.expire(ns_key, self.ttl_seconds)


# 全局单例：import 阶段不建立任何外部连接，首次 lookup/store/invalidate 时才懒加载 Redis
semantic_cache = SemanticCache()

__all__ = ["SemanticCache", "semantic_cache", "DEFAULT_THRESHOLD"]
