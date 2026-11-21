# 「掌柜智库」企业生产级 RAG 核心重构宪章 V2.1 (RAG优化.md)

> **文档定位**：本方案为经过架构自检与依赖纠偏后的 **企业生产级 RAG 核心模块 V2.1 终版蓝图**（聚焦 RAG 算法、数据架构、推理服务化、权限安全、后端入参透传与可观测性，不包含前端 UI 改动）。采用 **「Zcode 纯主控协调（零代码编写）+ 多子智能体零依赖正交并行」** 模式，完整整合了：**① 原项目 9 项代码级缺陷修复**、**② 2026 主流 Agentic RAG 升级**，以及 **③ 真实企业生产环境的 5 大硬性要求**。

---

## 一、 企业生产级 RAG 核心升级全景（五大硬性改造）

| 企业生产要求 | V1 练习版短板 | V2.1 企业生产级实现方案 |
| :--- | :--- | :--- |
| **1. 独立模型推理服务化** | 业务进程内直接加载 BGE-M3 与 Reranker，多 Worker 显存爆炸且阻塞事件循环 | 抽象统一推理客户端，支持通过环境变量无缝对接独立部署的 **TEI / Xinference / vLLM** HTTP 推理服务（保留 `local` 模式供本地开发调试） |
| **2. 延迟控制与流量路由** | 所有问题一律跑 `改写 → HyDE + 混合检索 + MCP联网 → Rerank`，P95 延迟高达 6–10 秒 | 引入 **Semantic Cache（按租户+角色隔离的语义缓存）** 与 **前置意图路由（Fast / Standard / Deep-KG 三车道）**：70% 简单查询走快车道跳过 HyDE 与联网，向量复用零重复计算 |
| **3. 多租户与权限隔离 (ACL)** | Milvus 仅按 `item_name` 过滤，API 入口无租户入参，存在严重跨部门越权召回风险 | **Early-Binding ACL**：API 入口透传 `tenant_id` 与 `user_roles`，Milvus 全集合写入 ACL 字段并经统一表达式构造器在 ANN 检索最底层强制前置过滤 |
| **4. 表格防腰斩与 Parent-Child** | 600 字递归切分直接腰斩长 Markdown 表格，丢失表头导致参数/故障码答错 | 重构切分器实现 **表格整块保护 + Small-to-Big 父子索引**：Milvus 存子块与带表头子表并绑定 `parent_id`，MongoDB 存完整父章节/完整表格，精排后自动回捞父文档 |
| **5. 无空窗热切、前置去重与观测** | 按 `file_title` 先删后插存在检索空窗期；重复上传重跑 MinerU/VL；更新后缓存脏读 | 在 **`node_entry` 入口层**基于原始文件字节做 SHA-256 去重（直接省掉 MinerU/VL 算力）；采用 `doc_version` / `is_active` 无空窗热切换并联动失效旧语义缓存与旧父块；接入 **Langfuse** 全链路追踪 |

---

## 二、 全局编码与企业级架构红线（主智能体注入给所有子智能体）

1. **框架与原生接口约束**：
   - 保持 `langchain-core` + `langchain-openai` + `langgraph` 编排模型调用与状态机；
   - 保持 `pymilvus`（`MilvusClient`、`AnnSearchRequest`、`WeightedRanker`）原生调用，**严禁引入** `langchain-milvus` 或废弃的 `LLMChain` / `RetrievalQA`；
   - 所有节点必须保留 `@node_log` 和 `@step_log` 装饰器；所有新增 Python 子包目录必须包含 `__init__.py`。
2. **安全与权限底线（Zero-Trust Retrieval）**：
   - 所有 Milvus `filter` / `expr` 必须通过 `utils/clients/milvus_expr_builder.py` 统一构建，**严禁手动 f-string 拼接用户输入**；
   - 任何在线检索查询必须强制附加 `tenant_id == "{safe_tenant}"` 与 `is_active == true` 条件，且反思重检节点**严禁清空 `tenant_id` 与 `user_roles`**；
   - 存量旧版 Milvus 集合若缺少 `tenant_id` / `is_active` 字段，启动入库前必须显式检测 Schema 并在日志中给出清晰迁移提示（或使用 V2 集合名 `kb_chunks_v2`）。
3. **防御式降级与零单点崩溃**：
   - 多路召回（向量、HyDE、MCP 联网、KG 图谱）、语义缓存、Langfuse 上报均需做好异常隔离与降级——外部监控或单一检索通道超时/为空时，**严禁抛 `ValueError` 中断主问答链路**。
4. **严格文件沙箱与自验证准出**：
   - 子智能体严禁修改自身任务卡【允许修改的文件列表】以外的任何文件，修改后必须运行【自检准出命令】并返回标准状态报告。

---

## 三、 V2.1 多智能体波次调度与文件沙箱矩阵（已消除所有 Wave 1 横向依赖）

| 波次 | 调度模式 | 责任子智能体 | 核心改造职责 | 独占可写文件沙箱（Write Scope） | 前置依赖 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Wave 0** | 串行基座 | **Sub-Agent 0**<br>（企业契约与公共存储层） | 锁定双图 State 企业字段（含 `query_dense_vector`）、配置项、MongoDB 历史正序、ACL 表达式构造器、父文档存储库与语义缓存库（含租户失效方法） | `pyproject.toml`, `common/config/lm_config.py`, `common/config/embedding_config.py`, `common/config/reranker_config.py`, `processor/import_processor/state.py`, `processor/query_processor/state.py`, `utils/clients/mongo_history_utils.py`, `utils/clients/milvus_expr_builder.py` (新增), `utils/clients/mongo_parent_store.py` (新增), `utils/cache/__init__.py` (新增), `utils/cache/semantic_cache.py` (新增) | 无 |
| **Wave 1** | **四路并行** | **Sub-Agent A**<br>（独立推理与 API 入口层） | Embedding/Reranker 支持 TEI/Xinference 独立 HTTP 服务、LLM 兼容修复、API 入口透传 `tenant_id/user_roles` 并修复 SSE 竞态与 `__close__` | `utils/lm/embedding_utils.py`, `utils/lm/reranker_utils.py`, `utils/lm/lm_utils.py`, `utils/sse_utils.py`, `api/query_service.py`, `api/file_import_service.py` | Wave 0 |
| **Wave 1** | **四路并行** | **Sub-Agent B**<br>（离线去重与父子索引） | **`node_entry` 前置文件 Hash 去重**、表格防腰斩 Parent-Child 切分、Contextual Chunking、Schema 兼容性检查、无空窗版本热切换 + 联动失效旧缓存与旧父块 | `processor/import_processor/nodes/node_entry.py`, `node_md_img.py`, `node_document_split.py`, `node_item_name_recognition.py`, `node_bge_embedding.py`, `node_import_milvus.py` | Wave 0 |
| **Wave 1** | **四路并行** | **Sub-Agent C**<br>（在线 ACL 检索与父块回捞） | 粗排 Top-20 + 强制 ACL 过滤、MCP 防崩降级、RRF/8K Rerank 去串行压缩 + 除零防护 + 从 `mongo_parent_store` 回捞父文档 | `utils/clients/milvus_utils.py`, `processor/query_processor/nodes/node_item_name_confirm.py`, `node_search_embedding.py`, `node_search_embedding_hyde.py`, `node_web_search_mcp.py`, `node_rrf.py`, `node_rerank.py` | Wave 0 |
| **Wave 1** | **四路并行** | **Sub-Agent D**<br>（轻量图谱与 ACL 通道） | 复用 Milvus `kb_graph_entity_names` 实现带 ACL/版本控制的轻量三元组抽取与按需查询 | `common/prompt/kg_triple_extract.prompt` (新增), `processor/import_processor/nodes/node_import_kg.py` (新增), `processor/query_processor/nodes/node_query_kg.py` (新增) | Wave 0 |
| **Wave 2** | 串行集成 | **Sub-Agent E**<br>（路由、反思与观测编排） | 新增前置意图路由（含语义缓存命中与向量复用）与 Agentic 反思重检节点（含清理首轮脏状态）、双图拓扑（含 `node_entry` 去重短路）、角标溯源与 Langfuse 追踪 | `utils/observability/__init__.py` (新增), `utils/observability/tracing.py` (新增), `processor/query_processor/nodes/node_intent_router.py` (新增), `processor/query_processor/nodes/node_query_expand_retry.py` (新增), `processor/import_processor/main_graph.py`, `processor/query_processor/main_graph.py`, `processor/query_processor/nodes/node_answer_output.py`, `common/prompt/answer_out.prompt`, `utils/task_utils.py` | Wave 1 (A+B+C+D) |
| **Wave 3** | 串行验收 | **Sub-Agent F**<br>（企业质量门禁评测） | 构建含 ACL 隔离、缓存租户隔离与失效、入口 Hash 去重、表格完整、空召回降级、重检清理与熔断断言的离线烟雾测试与 Ragas 四维评测 | `eval/golden_dataset.json` (新增), `eval/run_enterprise_eval.py` (新增) | Wave 2 |

---

## 四、 各波次子智能体专属任务卡（V2.1 纠偏终版）

---

### 【Wave 0 任务卡】企业契约、公共存储与安全表达式底座（Sub-Agent 0）

- **子智能体角色**：企业级契约与公共存储架构师（Sub-Agent 0）
- **只读参考文件**：`.env.example`, `utils/escape_milvus_string_utils.py`, `common/logging/logger.py`
- **允许修改/新增的文件列表**：
  1. `pyproject.toml`
  2. `common/config/lm_config.py`
  3. `common/config/embedding_config.py`
  4. `common/config/reranker_config.py`
  5. `processor/import_processor/state.py`
  6. `processor/query_processor/state.py`
  7. `utils/clients/mongo_history_utils.py`
  8. `utils/clients/milvus_expr_builder.py`（**新增文件**）
  9. `utils/clients/mongo_parent_store.py`（**新增文件**）
  10. `utils/cache/__init__.py`（**新增空文件**）
  11. `utils/cache/semantic_cache.py`（**新增文件**）

#### 精确实现指令：
1. **解除平台锁死与补齐独立推理配置**：
   - `pyproject.toml`：移除第 46 行 `win32` 平台限制；
   - `common/config/lm_config.py`：`LLM_DEFAULT_TEMPERATURE` 增加默认值 `"0.1"`；
   - `common/config/embedding_config.py`：新增 `mode: str`（`EMBEDDING_MODE`，默认 `"local"`，可选 `"remote"`）、`remote_url: str`（`EMBEDDING_REMOTE_URL`）、`remote_api_key: str`（`EMBEDDING_REMOTE_API_KEY`）；
   - `common/config/reranker_config.py`：新增 `mode: str`（`RERANKER_MODE`，默认 `"local"`，可选 `"remote"`）、`remote_url: str`（`RERANKER_REMOTE_URL`）、`remote_api_key: str`（`RERANKER_REMOTE_API_KEY`），默认模型名更新为 `"BAAI/bge-reranker-v2-m3"`。
2. **扩展双图 State 企业级契约**：
   - `processor/import_processor/state.py`：新增 `tenant_id: str`（`"default"`）、`access_roles: list[str]`（`["public"]`）、`doc_hash: str`（`""`）、`doc_version: str`（`""`）、`skip_import: bool`（`False`）、`parent_docs: list`（`[]`）。
   - `processor/query_processor/state.py`：新增 `tenant_id: str`（`"default"`）、`user_roles: list[str]`（`["public"]`）、`route_mode: str`（`"standard"`）、`query_dense_vector: list`（`[]`，供路由缓存、向量检索与缓存回写三处复用，消除重复 Embedding 计算）、`kg_docs: list`（`[]`）、`retry_count: int`（`0`）、`citations: list`（`[]`）。
3. **修复 MongoDB 历史对话倒序 Bug（`utils/clients/mongo_history_utils.py`）**：
   - 在 `get_recent_messages()` 中，`messages = list(cursor)` 后立即执行 `messages.reverse()`。
4. **新增统一安全过滤表达式构造器（`utils/clients/milvus_expr_builder.py`）**：
   - 封装 `build_milvus_filter(tenant_id="default", user_roles=None, item_names=None, only_active=True) -> str`：
     - 全量经 `escape_milvus_string()` 转义并用双引号包裹；
     - 强制拼入 `tenant_id == "{safe_tenant}"` 与（若 `only_active=True`）`is_active == true`；
     - `user_roles` 默认自动包含 `"public"`，生成 `array_contains_any(access_roles, ["public", ...])`；
     - `item_names` 非空时拼入 `item_name in [...]`。
5. **提前锁定 MongoDB 父文档与版本注册库（`utils/clients/mongo_parent_store.py`）**：
   - 复用 `MONGO_URL` / `MONGO_DB_NAME`，操作 `kb_parent_docs` 与 `kb_doc_registry`（若 MongoDB 未启动或连接异常需捕获日志并安全降级）；
   - 提供 5 个标准函数供 Wave 1 的 Sub-Agent B 与 Sub-Agent C 无依赖并行调用：
     - `check_doc_hash_unchanged(tenant_id, file_title, doc_hash) -> bool`
     - `save_parent_docs(parent_docs: list[dict]) -> None`
     - `fetch_parent_docs_by_ids(parent_ids: list[str]) -> dict[str, dict]`
     - `cleanup_old_parent_docs(tenant_id, file_title, active_version) -> int`（清理旧版本孤儿父块）
     - `update_active_doc_version(tenant_id, file_title, doc_hash, new_version) -> None`
6. **提前锁定租户隔离语义缓存模块（`utils/cache/semantic_cache.py`）**：
   - 实现 `SemanticCache` 单例 `semantic_cache`（优先对接 `REDIS_URL`，未配置则降级为带 `max_size=500` 与 `ttl_seconds=3600` 的进程内 LRU 缓存），缓存命名空间严格按 `f"{tenant_id}:{','.join(sorted(set(user_roles or ['public'])))}"` 隔离；
   - 提供 `lookup(tenant_id, user_roles, query_dense_vec, threshold=0.96) -> dict | None`、`store(tenant_id, user_roles, query_dense_vec, answer, citations, image_urls)`，以及 **`invalidate_tenant(tenant_id: str) -> int`**（文档热更新完成后立即清空该租户的旧语义缓存，彻底杜绝脏读！）。

#### 自检准出命令：
```bash
python3 -m py_compile common/config/lm_config.py common/config/embedding_config.py common/config/reranker_config.py processor/import_processor/state.py processor/query_processor/state.py utils/clients/mongo_history_utils.py utils/clients/milvus_expr_builder.py utils/clients/mongo_parent_store.py utils/cache/semantic_cache.py
```

---

### 【Wave 1 · 并行任务卡 A】独立推理服务化与 API 入口权限透传 + SSE 修复（Sub-Agent A）

- **子智能体角色**：推理服务解耦与后端接口工程师（Sub-Agent A）
- **只读参考文件**：`common/config/embedding_config.py`, `common/config/reranker_config.py`, `common/config/lm_config.py`, `processor/import_processor/state.py`, `processor/query_processor/state.py`
- **允许修改的文件列表**：
  1. `utils/lm/embedding_utils.py`
  2. `utils/lm/reranker_utils.py`
  3. `utils/lm/lm_utils.py`
  4. `utils/sse_utils.py`
  5. `api/query_service.py`
  6. `api/file_import_service.py`

#### 精确实现指令：
1. **Embedding 客户端支持独立推理服务（`utils/lm/embedding_utils.py`）**：
   - 保留 `generate_embeddings(texts: list[str]) -> dict` 返回格式 `{"dense": [...], "sparse": [...]}` 不变；
   - 当 `embedding_config.mode == "remote"` 时，使用全局 `requests.Session()` 连接池向 `embedding_config.remote_url`（兼容 Xinference / TEI / 自建 BGE-M3 HTTP API）请求向量；`mode == "local"` 时保留本地单例。
2. **Reranker 客户端支持独立推理服务与单结果安全包装（`utils/lm/reranker_utils.py`）**：
   - 实现 `score_pairs_safely(pairs: list[list[str]], max_length: int = 2048) -> list[float]`：空输入返回 `[]`；`mode == "remote"` 对接独立 HTTP Rerank API；`mode == "local"` 调用本地 `FlagReranker` 并兼容单结果标量 `float` 包装为 `list[float]`。
3. **LLM 私有参数兼容性与回调支持（`utils/lm/lm_utils.py`）**：
   - 仅当 `"qwen" in target_model.lower()` 时注入 `extra_body = {"enable_thinking": False}`；支持透传可选 `callbacks` 列表。
4. **修复 SSE 竞态并在 API 入口透传租户与角色权限（`utils/sse_utils.py`, `api/query_service.py`, `api/file_import_service.py`）**：
   - `utils/sse_utils.py`：`create_sse_queue(session_id)` 改为幂等复用/清空，避免覆盖主线程已建队列；
   - `api/query_service.py`：
     - `QueryRequest` 新增可选字段 `tenant_id: str = Field("default")`、`user_roles: list[str] = Field(default_factory=lambda: ["public"])`，并透传给 `create_query_default_state(...)`；
     - 在 `@app.post("/query")` 中当 `is_stream=True` 时，**主线程先同步执行 `clear_task(session_id)` 与 `create_sse_queue(session_id)`** 再提交后台任务；
     - 在 `run_query_graph` 结束发送 `SSEEvent.FINAL` 或 `SSEEvent.ERROR` 后，紧接着推送 `SSEEvent.CLOSE`；
   - `api/file_import_service.py`：`/upload` 接口支持可选表单参数 `tenant_id: str = Form("default")` 与 `access_roles: str = Form("public")`（逗号分隔转列表），透传至 `init_state["tenant_id"]` 与 `init_state["access_roles"]`。

#### 自检准出命令：
```bash
python3 -m py_compile utils/lm/embedding_utils.py utils/lm/reranker_utils.py utils/lm/lm_utils.py utils/sse_utils.py api/query_service.py api/file_import_service.py
```

---

### 【Wave 1 · 并行任务卡 B】入口前置去重、表格防腰斩 Parent-Child 与无空窗热切换（Sub-Agent B）

- **子智能体角色**：企业级文档解析与数据入库架构师（Sub-Agent B）
- **只读参考文件**：`processor/import_processor/state.py`, `utils/clients/milvus_expr_builder.py`, `utils/clients/mongo_parent_store.py`, `utils/cache/semantic_cache.py`, `utils/task_utils.py`
- **允许修改的文件列表**：
  1. `processor/import_processor/nodes/node_entry.py`
  2. `processor/import_processor/nodes/node_md_img.py`
  3. `processor/import_processor/nodes/node_document_split.py`
  4. `processor/import_processor/nodes/node_item_name_recognition.py`
  5. `processor/import_processor/nodes/node_bge_embedding.py`
  6. `processor/import_processor/nodes/node_import_milvus.py`

#### 精确实现指令：
1. **入口层原始文件 Hash 前置去重（`node_entry.py`）**：
   - 在校验文件类型并设置 `file_title` 后、进入昂贵的 MinerU PDF 解析与 VL 图片摘要**之前**，读取 `local_file_path` 原始字节计算 SHA-256 写入 `state["doc_hash"]`，生成 `state["doc_version"] = uuid.uuid4().hex[:12]`；
   - 调用 `check_doc_hash_unchanged(state["tenant_id"], state["file_title"], state["doc_hash"])`：若未变化，立即将 `state["skip_import"] = True` 并记录日志（由 Wave 2 在 `node_entry` 后直接短路至 `END`，节省 100% MinerU/VL/LLM 算力！）。
2. **修复无图 MD 状态卡死（`node_md_img.py`）**：
   - 在无图片目录或目录为空提前返回前，补齐调用 `add_done_task(state.get("task_id"), "node_md_img")`。
3. **表格防腰斩 + Parent-Child 父子切分（`node_document_split.py`）**：
   - 按 H1–H6 标题栈切分后，为每个完整章节生成唯一 `parent_id = f"{tenant_id}_{file_title}_{doc_version}_p{idx}"` 存入 `parent_docs`；
   - 正则识别连续以 `|` 开头的 Markdown 表格块：**严禁从表格中间切断**！`<= 2500` 字整表保留为单子块并绑定 `parent_id`；`> 2500` 字按行切分且**每个子表头强制复制原表前两行表头**；
   - 普通长正文按 600 字切分并携带 `parent_id`；将 `parent_docs` 写入 `state["parent_docs"]` 并调用 `save_parent_docs()` 持久化至 MongoDB。
4. **Contextual Chunking 上下文前缀增强（`node_bge_embedding.py`）**：
   - 向量化文本升级为 `f"【商品】{item_name}\n【文档】{file_title}\n【章节】{parent_title}\n【内容】{content}"`，批次大小提升至 16。
5. **ACL 入库、存量 Schema 检测与无空窗版本热切换（`node_item_name_recognition.py` & `node_import_milvus.py`）**：
   - `kb_chunks` 与 `kb_item_names` 的新建 Schema 新增 5 字段：`parent_id`（`VARCHAR`）、`tenant_id`（`VARCHAR`）、`access_roles`（`ARRAY` of `VARCHAR`）、`doc_version`（`VARCHAR`）、`is_active`（`BOOL`）；
   - **存量旧集合兼容性防护**：当 `has_collection()` 为 `True` 时，通过 `milvus_client.describe_collection()` 检查是否包含 `tenant_id` 和 `is_active` 字段，若缺失则抛出清晰的可操作异常提示运维升级集合名（如在 `.env` 配置 `CHUNKS_COLLECTION=kb_chunks_v2`）避免写入时静默错乱；
   - **无空窗热切换 + 缓存/旧父块联动清理**：
     1. 先写入 `is_active=True, doc_version=new_version` 的新版本数据并 `flush`；
     2. 再用 `escape_milvus_string` 按 `tenant_id == "{safe_tenant}" and file_title == "{safe_title}" and doc_version != "{safe_ver}"` 清理旧版本向量；
     3. 调用 `cleanup_old_parent_docs()` 清理 MongoDB 旧父块、`update_active_doc_version()` 更新版本注册表，并调用 **`semantic_cache.invalidate_tenant(tenant_id)`** 立即失效该租户的旧语义缓存！

#### 自检准出命令：
```bash
python3 -m py_compile processor/import_processor/nodes/node_entry.py processor/import_processor/nodes/node_md_img.py processor/import_processor/nodes/node_document_split.py processor/import_processor/nodes/node_item_name_recognition.py processor/import_processor/nodes/node_bge_embedding.py processor/import_processor/nodes/node_import_milvus.py
```

---

### 【Wave 1 · 并行任务卡 C】ACL 前置多路检索、优雅降级与父块回捞（Sub-Agent C）

- **子智能体角色**：企业级在线检索与精排容错专家（Sub-Agent C）
- **只读参考文件**：`processor/query_processor/state.py`, `utils/clients/milvus_expr_builder.py`, `utils/clients/mongo_parent_store.py`, `utils/lm/reranker_utils.py`
- **允许修改的文件列表**：
  1. `utils/clients/milvus_utils.py`
  2. `processor/query_processor/nodes/node_item_name_confirm.py`
  3. `processor/query_processor/nodes/node_search_embedding.py`
  4. `processor/query_processor/nodes/node_search_embedding_hyde.py`
  5. `processor/query_processor/nodes/node_web_search_mcp.py`
  6. `processor/query_processor/nodes/node_rrf.py`
  7. `processor/query_processor/nodes/node_rerank.py`

#### 精确实现指令：
1. **粗排扩容（`utils/clients/milvus_utils.py`）**：将 `create_hybrid_search_requests` 与 `hybrid_search` 默认 `limit` 从 `5` 提升至 `20`。
2. **全链路强制 Early-Binding ACL 前置过滤（`node_item_name_confirm.py`, `node_search_embedding.py`, `node_search_embedding_hyde.py`）**：
   - `node_item_name_confirm.py`：调用 `get_llm_client(json_mode=True)`；检索 `kb_item_names` 强制传入 `build_milvus_filter(tenant_id=state["tenant_id"], user_roles=state["user_roles"])`；
   - `node_search_embedding.py` 与 `node_search_embedding_hyde.py`：
     - 使用 `build_milvus_filter(tenant_id=state["tenant_id"], user_roles=state["user_roles"], item_names=state.get("item_names"), only_active=True)`，支持 `item_names` 为空时不抛 `ValueError`；
     - `output_fields` 补充 `"parent_id"`；
     - `node_search_embedding_hyde.py`：若 `state.get("route_mode") == "fast"` 直接返回 `{"hyde_embedding_chunks": []}`。
3. **MCP 联网搜索按需触发与防崩降级（`node_web_search_mcp.py`）**：
   - `route_mode == "fast"` 时直接返回 `{"web_search_docs": []}`；其余模式严格判空与异常捕获，失败降级返回 `[]`。
4. **RRF 与 8K Rerank 优雅降级 + Small-to-Big 父文档回捞（`node_rrf.py` & `node_rerank.py`）**：
   - `node_rrf.py`：移除“任一路为空即抛 `ValueError`”校验；只融合非空通道，保留窗口扩大至 Top-15；
   - `node_rerank.py`：
     - 合并 `rrf_chunks`、`web_search_docs` 及 `state.get("kg_docs") or []`，全空时优雅返回 `{"reranked_docs": []}`；
     - **彻底删除串行 LLM 切片压缩循环**；调用 `score_pairs_safely`（需在函数内延迟或安全导入 `utils.lm.reranker_utils.score_pairs_safely`；若测试环境尚未替换，fallback 到 `get_reranker_model().compute_score` 并兼容单标量）；修复断崖截断除零风险（`max(abs(curr_score), 1e-6)`）；
     - **Small-to-Big 父块回捞**：截断后收集非空 `parent_id`，调用 `fetch_parent_docs_by_ids(parent_ids)` 回捞完整父章节/完整表格并去重替换 `chunk["text"]`。

#### 自检准出命令：
```bash
python3 -m py_compile utils/clients/milvus_utils.py processor/query_processor/nodes/node_item_name_confirm.py processor/query_processor/nodes/node_search_embedding.py processor/query_processor/nodes/node_search_embedding_hyde.py processor/query_processor/nodes/node_web_search_mcp.py processor/query_processor/nodes/node_rrf.py processor/query_processor/nodes/node_rerank.py
```

---

### 【Wave 1 · 并行任务卡 D】带 ACL 与版本控制的轻量知识图谱通道（Sub-Agent D）

- **子智能体角色**：轻量知识图谱工程师（Sub-Agent D）
- **只读参考文件**：`common/config/milvus_config.py`, `utils/clients/milvus_expr_builder.py`, `utils/lm/embedding_utils.py`, `utils/lm/lm_utils.py`
- **允许新增的文件列表（严禁修改已有业务文件）**：
  1. `common/prompt/kg_triple_extract.prompt`（**新增文件**）
  2. `processor/import_processor/nodes/node_import_kg.py`（**新增文件**）
  3. `processor/query_processor/nodes/node_query_kg.py`（**新增文件**）

#### 精确实现指令：
1. **三元组抽取模板（`common/prompt/kg_triple_extract.prompt`）**：限定抽取 `导致故障`、`排查步骤`、`适用配件/耗材`、`参数对比/依赖` 4 类高价值关系，强制 JSON 输出 `{"triples": [{"head", "relation", "tail", "evidence"}]}`。
2. **离线图谱入库节点（`node_import_kg.py`）**：复用 `milvus_config.entity_name_collection`，Schema 含 `tenant_id`、`access_roles`（ARRAY）、`doc_version`、`is_active` 及 BGE-M3 双路向量；采用先写新版本后删旧版本的无空窗切换逻辑，单块异常跳过绝不阻塞主流程。
3. **在线图谱路由查询节点（`node_query_kg.py`）**：仅当 `state.get("route_mode") == "deep_kg"` 时执行图谱混合检索（强制注入 `build_milvus_filter` ACL 过滤，返回 `limit=8` 条 `type="kg"` 文档）；其余车道零开销返回 `{"kg_docs": []}`。

#### 自检准出命令：
```bash
python3 -m py_compile processor/import_processor/nodes/node_import_kg.py processor/query_processor/nodes/node_query_kg.py
```

---

### 【Wave 2 · 集成任务卡 E】意图路由、Agentic 反思重检与 Langfuse 全链路观测（Sub-Agent E）

> **主智能体派发前提**：Wave 1 的 Sub-Agent A、B、C、D 全部回报 `COMPLETED` 且验收通过。

- **子智能体角色**：LangGraph 总编排与可观测性架构师（Sub-Agent E）
- **只读参考文件**：`processor/import_processor/state.py`, `processor/query_processor/state.py`, `utils/cache/semantic_cache.py`, `processor/query_processor/nodes/node_rerank.py`
- **允许修改/新增的文件列表**：
  1. `utils/observability/__init__.py`（**新增空文件**）
  2. `utils/observability/tracing.py`（**新增文件**）
  3. `processor/query_processor/nodes/node_intent_router.py`（**新增文件**）
  4. `processor/query_processor/nodes/node_query_expand_retry.py`（**新增文件**）
  5. `processor/import_processor/main_graph.py`
  6. `processor/query_processor/main_graph.py`
  7. `processor/query_processor/nodes/node_answer_output.py`
  8. `common/prompt/answer_out.prompt`
  9. `utils/task_utils.py`（补充新节点中文映射）

#### 精确实现指令：
1. **接入 Langfuse 线上可观测模块（`utils/observability/tracing.py`）**：
   - 封装 `get_langfuse_callback(session_id, tenant_id, user_roles)`：配置 `LANGFUSE_PUBLIC_KEY` / `LANGFUSE_SECRET_KEY` 时返回 `CallbackHandler`，未配置或未安装依赖时优雅返回 `None`；
   - 提供 `record_rag_metrics(session_id, route_mode, latency_ms, top_score, retry_count, cache_hit)` 结构化指标打点函数。
2. **新增前置意图路由与语义缓存节点（`processor/query_processor/nodes/node_intent_router.py`）**：
   - 在 `node_item_name_confirm` 后执行：
     1. 调用 `generate_embeddings([rewritten_query])` 算出 `dense_vec` 并写入 **`state["query_dense_vector"] = dense_vec`**（供下游缓存回写复用）；
     2. 查询 `semantic_cache.lookup(tenant_id, user_roles, dense_vec)`：命中则填回 `answer`/`citations`/`image_urls` 并设 `route_mode = "cache_hit"` 短路直达 `node_answer_output`；
     3. 未命中则分类路由：`deep_kg`（多商品对比或故障/因果/排查/配件词）、`fast`（短句单点参数/开关/尺寸/保修查询）、`standard`（其余开放性问题）。
3. **新增 Agentic 反思重检节点（`processor/query_processor/nodes/node_query_expand_retry.py`）**：
   - 当 `node_rerank` 后最高分 `< 0.40` 且 `retry_count < 1` 时触发：
     - 扩展改写 `rewritten_query`、`retry_count += 1`、清空 `item_names`（**严禁清空 `tenant_id` 与 `user_roles`**）、将 `route_mode` 升级为 `"standard"`；
     - **显式清理上一轮脏检索状态**：返回字典中必须重置 `"embedding_chunks": []`, `"hyde_embedding_chunks": []`, `"rrf_chunks": []`, `"reranked_docs": []`，防止重检时混入首轮残留数据。
4. **更新双图编排拓扑与角标溯源生成**：
   - `processor/import_processor/main_graph.py`：在 `route_after_entry` 中**优先检查 `if state.get("skip_import"): return END`**（原始文件 Hash 未变时直接短路跳过 MinerU/VL/切分/入库！）；在 `node_import_milvus` 后接入 `node_import_kg -> END`。
   - `processor/query_processor/main_graph.py`：串联 `node_item_name_confirm -> node_intent_router` →（`cache_hit` 直达 `node_answer_output`，否则四路并行 `node_search_embedding` / `node_search_embedding_hyde` / `node_web_search_mcp` / `node_query_kg`）→ `node_rrf`（仅汇聚本地向量+HyDE）→ `node_rerank`（汇聚 RRF + Web + KG 并回捞父块）→ 条件边（低分重检至 `node_query_expand_retry` 再扇出检索，否则输出）→ `node_answer_output -> END`。
   - `node_answer_output.py` & `common/prompt/answer_out.prompt`：无召回文档时输出友好拒答不抛异常；为参考切片/表格/三元组分配 `[1][2]` 角标并写入 `state["citations"]`；非缓存命中且有有效召回结果时，直接复用 `state["query_dense_vector"]` 回写 `semantic_cache.store()` 并调用 `record_rag_metrics()`。

#### 自检准出命令：
```bash
python3 -m py_compile utils/observability/tracing.py processor/query_processor/nodes/node_intent_router.py processor/query_processor/nodes/node_query_expand_retry.py processor/import_processor/main_graph.py processor/query_processor/main_graph.py processor/query_processor/nodes/node_answer_output.py utils/task_utils.py
```

---

### 【Wave 3 · 验收任务卡 F】企业级安全回归与 Ragas 自动化评测门禁（Sub-Agent F）

> **主智能体派发前提**：Wave 2 已完成且验收通过。

- **子智能体角色**：企业级 RAG 质量与安全评测专家（Sub-Agent F）
- **只读参考文件**：`utils/clients/milvus_expr_builder.py`, `utils/cache/semantic_cache.py`, `processor/import_processor/nodes/node_document_split.py`, `processor/query_processor/main_graph.py`
- **允许新增的文件列表**：
  1. `eval/golden_dataset.json`（**新增文件**）
  2. `eval/run_enterprise_eval.py`（**新增文件**）

#### 精确实现指令：
1. **构造企业级测试集（`eval/golden_dataset.json`）**：覆盖 10 条样本（快车道单点查参数、长表格故障码查询、多商品对比触发 `deep_kg`、跨租户越权拦截测试、无匹配内容低分反思重检与拒答）。
2. **编写企业级门禁脚本（`eval/run_enterprise_eval.py`）**：
   - `--mode smoke`（零外部依赖离线门禁，必须 100% PASS）：
     1. **ACL 隔离与防注入断言**：校验 `build_milvus_filter(tenant_id="dept_a", user_roles=["rd"])` 含 `tenant_id == "dept_a"`、`is_active == true`、`array_contains_any(access_roles, ...)`，且特殊引号安全转义；
     2. **语义缓存隔离与热切失效断言**：校验 `tenant_a` 缓存不被 `tenant_b` 命中，且调用 `invalidate_tenant("tenant_a")` 后缓存立即清空；
     3. **表格防腰斩断言**：构造 3000 字长 Markdown 表格喂给 `node_document_split`，验证每个表格子块均完整保留原表头且绑定了合法 `parent_id`；
     4. **路由、防崩与重检清理断言**：验证简单问题走 `"fast"`、故障对比走 `"deep_kg"`、空召回与 0 分不抛异常、`node_query_expand_retry` 清空旧切片且保留 `tenant_id`/`user_roles`、`retry_count == 1` 正常熔断。
   - `--mode ragas`：在线运行 `golden_dataset.json` 输出包含四维质量指标、P95 延迟与缓存命中率的 `eval/enterprise_eval_report.json`。

#### 自检准出命令：
```bash
python3 -m py_compile eval/run_enterprise_eval.py && python3 eval/run_enterprise_eval.py --mode smoke
```
