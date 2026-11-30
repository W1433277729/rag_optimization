# 企业级 RAG 智库实现指南（源码级技术文档）

> 本文档严格基于项目真实源码编写，完整覆盖离线文档导入、在线多路检索问答、核心数据契约、多租户 ACL 治理、语义缓存、配置参数、可观测性与评测排障体系。

---

## 1. RAG 整体架构与技术栈总览

![[00_RAG_总流程图.md]]

### 1.1 系统双链路架构说明

系统基于 LangGraph 状态图编排，拆分为**离线导入链路（`kb_import_app`）**与**在线查询链路（`query_app`）**两条独立编排流水线，通过 Milvus、MongoDB、MinIO 与 Redis（或进程内 LRU）实现存储解耦与数据协同：

1. **离线导入链路（`processor/import_processor/main_graph.py`）**
   - **入口校验与前置去重**：按 1MB 分块流式计算原始文件 SHA-256，校验 MongoDB 文档版本注册表 `kb_doc_registry`；文件未变时直接短路至 `END`，避免重复解析与向量化开销。
   - **多格式解析与多模态增强**：支持 `.pdf`（通过 MinerU 云端 VLM API 解析为 Markdown）与 `.md` 直接导入；对 Markdown 中的本地图片调用视觉大模型（VL LLM）生成语义摘要，并上传至 MinIO 替换图床 URL。
   - **父子切分与表格防腰斩**：按 H1–H6 多级标题切分父级章节文档块持久化至 MongoDB `kb_parent_docs`；对正文与 Markdown 表格分离切分（超长表格按行切分并强制复制前 2 行表头），保障 Small-to-Big 上下文完整性。
   - **主体识别与 Contextual Chunking 双路向量化**：LLM 提取核心商品/主体名并写入 `ITEM_NAME_COLLECTION`；构造 `【商品】【文档】【章节】【内容】` 上下文增强文本，经 BGE-M3 批量生成稠密 + 稀疏双路向量。
   - **无空窗热切换与图谱增强通道**：切片向量按 `insert -> flush -> delete 旧版本 -> 清理旧父块 -> 更新版本注册表 -> 失效租户语义缓存` 顺序完成热切换；末端串联容错隔离的知识图谱三元组抽取入库节点（`node_import_kg`）。

2. **在线查询链路（`processor/query_processor/main_graph.py`）**
   - **多轮指代消解与实体确认**：读取 MongoDB 会话历史，通过 LLM JSON Mode 改写问题并提取实体名，在 `ITEM_NAME_COLLECTION` 上执行强制 ACL 混合检索；按阈值分流为直接确认、多选一反问短路或库无实体拒答短路。
   - **前置意图路由与语义缓存**：单次计算问题稠密向量，查询租户+角色隔离的语义缓存（命中即短路直达答案输出）；未命中则将查询分类为 `fast` / `standard` / `deep_kg` 三种路由模式。
   - **四路并行召回与两级汇聚**：按路由模式并行扇出至 `node_search_embedding`（本地混合检索）、`node_search_embedding_hyde`（HyDE 增强检索）、`node_web_search_mcp`（百炼 MCP 联网搜索）与 `node_query_kg`（知识图谱混合检索）；其中本地向量与 HyDE 先汇合至 `node_rrf` 执行倒数排名融合，再与 Web/KG 一同汇合至 `node_rerank`。
   - **跨编码器精排与 Small-to-Big 父块回捞**：跨编码器批量打分并执行动态断崖截断（Gap Detection），随后按 `parent_id` 从 MongoDB 批量回捞完整父章节/完整表格。
   - **Agentic 反思重检与答案溯源**：当最高精排分低于 `0.40` 且重检次数 `< 1` 时触发确定性查询扩展重检（放宽商品过滤但严守租户与 ACL 隔离，并强制清理脏状态）；最终由 `node_answer_output` 生成带 `[1][2]...` 角标溯源与图片链接的答案，支持 SSE 实时流式推送、语义缓存回写与结构化指标上报。

### 1.2 核心技术栈与模块分工

| 技术维度 | 核心组件 / 实现 | 源码位置 | 说明 |
| :--- | :--- | :--- | :--- |
| 图编排引擎 | LangGraph (`StateGraph`) | `processor/import_processor/main_graph.py`、`processor/query_processor/main_graph.py` | 驱动离线 8 节点状态图与在线 10 节点并行/循环状态图 |
| Web / 流式服务 | FastAPI + SSE (`StreamingResponse`) | `api/file_import_service.py`、`api/query_service.py`、`utils/sse_utils.py` | 分别承载文件导入服务与在线问答/SSE 流式推送服务 |
| 对话与视觉 LLM | `langchain_openai.ChatOpenAI`（OpenAI 兼容接口） | `utils/lm/lm_utils.py`、`common/config/lm_config.py` | 支持 JSON Mode、`qwen` 系列关闭 `enable_thinking`、按 `(model, json_mode)` 缓存实例；传 `callbacks` 时绕过缓存防串用 |
| 双路向量模型 | BGE-M3（`local` / `remote` 双模式） | `utils/lm/embedding_utils.py`、`common/config/embedding_config.py` | 输出 `dense`（1024 维稠密）+ `sparse`（稀疏字典）；远程支持自建聚合/TEI/OpenAI-Xinference，异常自动降级本地 |
| 跨编码器精排 | `FlagReranker`（`local` / `remote` 双模式） | `utils/lm/reranker_utils.py`、`common/config/reranker_config.py` | 默认 `BAAI/bge-reranker-v2-m3`；远程支持 TEI/OpenAI/自建批量 API，全通道失败降级返回中性 `0.0` 分 |
| 向量数据库 | Milvus (`MilvusClient`) | `utils/clients/milvus_utils.py`、`utils/clients/milvus_expr_builder.py` | 存储切片、实体名与图谱三元组；HNSW + `SPARSE_INVERTED_INDEX` 混合检索 + `WeightedRanker` |
| 文档与会话存储 | MongoDB (`pymongo`) | `utils/clients/mongo_parent_store.py`、`utils/clients/mongo_history_utils.py` | 存储父文档块（`kb_parent_docs`）、版本注册表（`kb_doc_registry`）与会话历史（`chat_message`） |
| 对象存储（图床） | MinIO (`minio`) | `utils/clients/minio_utils.py` | 托管 Markdown 提取图片，桶策略为公开只读（`s3:GetObject`） |
| 语义缓存 | Redis 优先 / 进程内 LRU 兜底 | `utils/cache/semantic_cache.py` | 按 `tenant_id:sorted_roles` 物理隔离，默认余弦阈值 `0.96`、TTL `3600s` |
| 文档解析与联网 | MinerU VLM API / 百炼 MCP (`MCPServerStreamableHttp`) | `node_pdf_to_md.py`、`node_web_search_mcp.py` | PDF 云端转 Markdown；在线调用 `bailian_web_search` 工具 |
| 限流与可观测性 | Loguru + Langfuse + 滑动窗口限速器 | `common/logging/logger.py`、`utils/observability/tracing.py`、`utils/rate_limit_utils.py` | 节点/步骤耗时装饰器、Langfuse 链路追踪、`[RAG_METRICS]` 结构化日志、API 滑动窗口限速（3000 次/60s） |

### 1.3 API 与 SSE 流式入口

#### 文件导入服务（`api/file_import_service.py`，监听 `0.0.0.0:8000`）

CORS 配置：`allow_origins=['*']`、`allow_methods=['*']`、`allow_headers=['*']`。

| 路由 | 方法 | 请求参数 / 行为 | 响应内容 |
| :--- | :--- | :--- | :--- |
| `/import.html` | `GET` | 返回静态导入页面 `page/import.html` | `FileResponse (text/html)` |
| `/upload` | `POST` | 接收 `files: list[UploadFile]` 及 Form 字段 `tenant_id`（默认 `'default'`，空值回落）、`access_roles`（默认 `'public'`，支持中英文逗号分隔并强制注入 `'public'`）；落盘至 `output/{YYYYMMDD}/{task_id}/{filename}` 后通过 `BackgroundTasks` 异步执行 `run_graph_task`（调用 `kb_import_app.stream(..., stream_mode='updates')`） | `{code, message, task_ids}` |
| `/status/{task_id}` | `GET` | 查询单进程内存态任务追踪字典（`utils/task_utils.py`） | `{code, task_id, status, done_list, running_list}` |

#### 在线问答服务（`api/query_service.py`，监听 `127.0.0.1:8001`）

CORS 配置：`allow_origins=['*']`、`allow_methods=['*']`、`allow_headers=['*']`。

| 路由 | 方法 | 请求参数 / 行为 | 响应内容 |
| :--- | :--- | :--- | :--- |
| `/chat.html` | `GET` | 返回 `page/chat.html`（不存在抛 404） | `FileResponse` |
| `/health` | `GET` | 健康检查 | `{"ok": True}` |
| `/query` | `POST` | 接收 `QueryRequest(query, session_id=None, is_stream=False, tenant_id='default', user_roles=['public'])`；`tenant_id` 与 `user_roles` 入口强归一化。**流式模式**在主线程同步 `clear_task` + `create_sse_queue` 后交由 `BackgroundTasks` 运行 `run_query_graph` 并立即返回；**非流式模式**同步执行 `run_query_graph` | 流式：`{message, session_id}`；非流式：`{session_id, message, answer, done_list, image_urls, error}` |
| `/stream/{session_id}` | `GET` | 建立 SSE 长连接 `StreamingResponse(sse_generator(session_id, request), media_type='text/event-stream')` | SSE 事件流 |
| `/history/{session_id}` | `GET` | 调用 `mongo_history_utils.get_recent_messages(session_id)` 并将 `_id` 转为 `str` | `{session_id, items}` |
| `/history/{session_id}` | `DELETE` | 调用 `mongo_history_utils.clear_history(session_id)` | `{message, deleted_count}` |

#### SSE 事件协议与任务进度机制（`utils/sse_utils.py`、`utils/task_utils.py`）

- **队列与竞态防护**：进程内字典 `_session_stream[session_id] -> queue.Queue`。`create_sse_queue` 具备幂等性（已存在时先 drain 残留事件并复用同一队列对象），解决主线程建队与后台任务覆盖引发的竞态丢事件问题。`sse_generator` 通过 `loop.run_in_executor(None, stream_queue.get, True, 1.0)` 轮询队列以避免阻塞 asyncio 事件循环，检测到 `request.is_disconnected()` 或 `__close__` 退出并在 `finally` 中调用 `remove_sse_queue`。
- **SSE 事件枚举（`SSEEvent`）**：
  - `ready`：连接建立信号
  - `progress`：节点进度快照（`status` / `done_list` / `running_list`），由 `utils/task_utils.py` 在 `is_stream=True` 或 `push_queue=True` 时自动推送，内置 `_NODE_NAME_TO_CN` 覆盖入库图与查询图共 23 个节点 ID 到中文展示名的映射
  - `delta`：LLM 流式生成增量文本块
  - `final`：最终完整答案、状态与图片 URL（正常完成时发送 `FINAL` 后紧跟 `__close__`）
  - `error`：异常错误信息（异常时更新状态为 `failed`、推送 `ERROR` 后紧跟 `__close__`）
  - `__close__`：内部关闭连接信号

---

## 2. 核心数据契约

### 2.1 `ImportGraphState` 字段明细表

定义文件：`processor/import_processor/state.py`。采用标准 `TypedDict`（共 18 个字段），未声明 `Annotated` 自定义 Reducer，全部字段遵循 LangGraph 默认覆盖更新语义；提供 `graph_default_state` 及深拷贝工厂函数 `create_default_state(**overrides)` / `get_default_state()`。

| 字段名 | 类型 | 默认值 | Reducer | 语义说明 |
| :--- | :--- | :--- | :--- | :--- |
| `task_id` | `str` | `""` | 默认覆盖 | 导入任务唯一标识，用于登记各节点运行中与已完成状态 |
| `is_md_read_enabled` | `bool` | `False` | 默认覆盖 | 流程控制标记：是否启用 Markdown 直接导入分支 |
| `is_pdf_read_enabled` | `bool` | `False` | 默认覆盖 | 流程控制标记：是否启用 PDF 解析导入分支 |
| `local_dir` | `str` | `""` | 默认覆盖 | 本地输出目录（PDF 转 MD 输出目录，缺失时 `node_pdf_to_md` 回落为 `PROJECT_ROOT / "output"`） |
| `local_file_path` | `str` | `""` | 默认覆盖 | 传入的原始本地文件路径（`.md` 或 `.pdf`） |
| `file_title` | `str` | `""` | 默认覆盖 | 文档标题（不含扩展名的文件名 `stem`） |
| `pdf_path` | `str` | `""` | 默认覆盖 | PDF 文件路径（`.md` 分支在 `node_entry` 中置为 `None`） |
| `md_path` | `str` | `""` | 默认覆盖 | Markdown 文件路径（`.pdf` 分支初始置 `None`，后续由 `node_pdf_to_md` / `node_md_img` 写为 `Path` 对象） |
| `md_content` | `str` | `""` | 默认覆盖 | Markdown 文档全文内容 |
| `chunks` | `list` | `[]` | 默认覆盖 | 文档切分后的子块列表，随流水线逐步补充 `item_name`、`dense_vector`、`sparse_vector` 等字段 |
| `item_name` | `str` | `""` | 默认覆盖 | LLM 从文档前 K 个切片识别出的核心商品/项目名称 |
| `embeddings_content` | `list` | `[]` | 默认覆盖 | 完成 BGE-M3 双路向量化后的切片列表（供 `node_import_milvus` 写入向量库） |
| `tenant_id` | `str` | `"default"` | 默认覆盖 | 租户（部门）标识，入库全链路强制隔离维度 |
| `access_roles` | `list[str]` | `["public"]` | 默认覆盖 | 可访问该文档的角色白名单（归一化后始终包含 `"public"`） |
| `doc_hash` | `str` | `""` | 默认覆盖 | 原始文件字节 SHA-256 十六进制指纹，用于入口前置去重 |
| `doc_version` | `str` | `""` | 默认覆盖 | 本次入库版本号（12 位 uuid hex），用于无空窗热切换与父子版本对齐 |
| `skip_import` | `bool` | `False` | 默认覆盖 | 入口前置去重短路标记：`True` 表示原始文件未变化，`node_entry` 后直接短路至 `END` |
| `parent_docs` | `list` | `[]` | 默认覆盖 | 父级章节/整表文档块列表（Small-to-Big 召回用，由 `node_document_split` 持久化至 MongoDB） |

### 2.2 `QueryGraphState` 字段明细表

定义文件：`processor/query_processor/state.py`。采用标准 `TypedDict`（共 21 个字段），未声明 `Annotated` 自定义 Reducer，全部采用 LangGraph 默认覆写语义；提供 `query_graph_default_state` 及深拷贝辅助函数 `create_query_default_state` / `get_query_default_state` / `copy_query_state`。

| 字段名 | 类型 | 默认值 | Reducer | 语义说明 |
| :--- | :--- | :--- | :--- | :--- |
| `session_id` | `str` | `""` | 默认覆盖 | 会话唯一标识 |
| `original_query` | `str` | `""` | 默认覆盖 | 用户原始问题 |
| `embedding_chunks` | `list` | `[]` | 默认覆盖 | 普通本地向量混合检索召回切片 |
| `hyde_embedding_chunks` | `list` | `[]` | 默认覆盖 | HyDE 假设性文档向量混合检索召回切片 |
| `web_search_docs` | `list` | `[]` | 默认覆盖 | 百炼 MCP 联网搜索召回文档 |
| `rrf_chunks` | `list` | `[]` | 默认覆盖 | RRF 倒数排名融合排序后的切片（仅融合本地向量与 HyDE） |
| `reranked_docs` | `list` | `[]` | 默认覆盖 | 跨编码器精排及 Small-to-Big 父块回捞后的最终 Top-K 文档 |
| `prompt` | `str` | `""` | 默认覆盖 | 组装好的 Prompt（定义在 State 中，当前 `node_answer_output` 使用局部变量 `answer_prompt` 未写回该字段） |
| `answer` | `str` | `""` | 默认覆盖 | 最终生成的答案（或反问 / 拒答 / 缓存命中答案） |
| `item_names` | `List[str]` | `[]` | 默认覆盖 | 提取并确认后的核心商品/主体名称列表 |
| `rewritten_query` | `str` | `""` | 默认覆盖 | 指代消解改写后或反思重检扩展后的独立问题 |
| `history` | `list` | `[]` | 默认覆盖 | 历史对话记录（定义在 State 中，当前节点实际直接从 MongoDB 实时读取） |
| `is_stream` | `bool` | `False` | 默认覆盖 | 是否流式输出标记 |
| `image_urls` | `List[str]` | `[]` | 默认覆盖 | 答案中引用的图片链接列表 |
| `tenant_id` | `str` | `"default"` | 默认覆盖 | 租户（部门）标识，全链路强制 ACL 前置过滤 |
| `user_roles` | `list[str]` | `["public"]` | 默认覆盖 | 当前用户角色列表，归一化后始终包含 `"public"` |
| `route_mode` | `str` | `"standard"` | 默认覆盖 | 路由模式：`fast` / `standard` / `deep_kg` / `cache_hit` |
| `query_dense_vector` | `list` | `[]` | 默认覆盖 | 用户问题稠密向量（`node_intent_router` 单次计算，供语义缓存查询与 `node_answer_output` 缓存回写复用） |
| `kg_docs` | `list` | `[]` | 默认覆盖 | 知识图谱通道召回文档 |
| `retry_count` | `int` | `0` | 默认覆盖 | Agentic 反思重检次数（`< 1` 才允许重检，防止死循环） |
| `citations` | `list` | `[]` | 默认覆盖 | 答案角标溯源信息 `[1][2]...` |

### 2.3 Milvus 集合 Schema 与索引策略

客户端封装位于 `utils/clients/milvus_utils.py`（单例 `MilvusClient(uri=MILVUS_URL)`）。所有集合均启用 `auto_id=True, enable_dynamic_field=True`，统一采用 **HNSW 稠密索引 + `SPARSE_INVERTED_INDEX` 稀疏索引**，双路混合检索由 `create_hybrid_search_requests`（`dense_vector` `COSINE` + `sparse_vector` `IP`，默认粗排召回 `DEFAULT_RECALL_LIMIT = 20`）与 `hybrid_search`（`WeightedRanker`）完成；主键批量回查 `fetch_chunks_by_chunk_ids` 优先使用 `get(batch_size=100)`，失败时通过 `_coerce_int64_ids` 强转 `int` 后回退 `query`。

#### 1) 切片向量集合：`CHUNKS_COLLECTION`（默认 `kb_chunks`，V2 迁移建议 `kb_chunks_v2`）

定义位置：`processor/import_processor/nodes/node_import_milvus.py`

| 字段名 | 数据类型 | 约束 / 维度 | 说明 |
| :--- | :--- | :--- | :--- |
| `chunk_id` | `INT64` | Primary Key, `auto_id=True` | 切片主键 |
| `content` | `VARCHAR` | `max_length=65535` | 切片正文内容 |
| `title` | `VARCHAR` | `max_length=512` | 当前子块标题 |
| `parent_title` | `VARCHAR` | `max_length=512` | 所属父章节标题 |
| `file_title` | `VARCHAR` | `max_length=512` | 所属文档标题（`stem`） |
| `item_name` | `VARCHAR` | `max_length=512` | 归属商品/实体名 |
| `part` | `INT8` | — | 同章节内切片序号 |
| `parent_id` | `VARCHAR` | `max_length=1024` | 关联 MongoDB 父文档块 ID（治理必填字段） |
| `tenant_id` | `VARCHAR` | `max_length=128` | 租户隔离标识（治理必填字段） |
| `access_roles` | `ARRAY<VARCHAR(128)>` | `max_capacity=16` | 可访问角色白名单（治理必填字段） |
| `doc_version` | `VARCHAR` | `max_length=64` | 文档入库版本号（治理必填字段） |
| `is_active` | `BOOL` | — | 生效/软删除标记（治理必填字段） |
| `dense_vector` | `FLOAT_VECTOR` | `dim=1024` | BGE-M3 稠密向量 |
| `sparse_vector` | `SPARSE_FLOAT_VECTOR` | — | BGE-M3 稀疏向量 |

#### 2) 核心实体/商品名称集合：`ITEM_NAME_COLLECTION`（默认 `kb_item_names`，V2 迁移建议 `kb_item_names_v2`）

定义位置：`processor/import_processor/nodes/node_item_name_recognition.py`

| 字段名 | 数据类型 | 约束 / 维度 | 说明 |
| :--- | :--- | :--- | :--- |
| `pk` | `INT64` | Primary Key, `auto_id=True` | 实体记录主键 |
| `file_title` | `VARCHAR` | `max_length=65535` | 所属文档标题 |
| `item_name` | `VARCHAR` | `max_length=65535` | 识别出的核心主体/商品名称 |
| `parent_id` | `VARCHAR` | `max_length=1024` | 治理必填字段 |
| `tenant_id` | `VARCHAR` | `max_length=128` | 租户隔离标识（治理必填字段） |
| `access_roles` | `ARRAY<VARCHAR(128)>` | `max_capacity=16` | 角色白名单（治理必填字段） |
| `doc_version` | `VARCHAR` | `max_length=64` | 文档版本号（治理必填字段） |
| `is_active` | `BOOL` | — | 生效标记（治理必填字段） |
| `dense_vector` | `FLOAT_VECTOR` | `dim=1024` | `item_name` 稠密向量 |
| `sparse_vector` | `SPARSE_FLOAT_VECTOR` | — | `item_name` 稀疏向量 |

#### 3) 知识图谱三元组集合：`ENTITY_NAME_COLLECTION`（默认 `kb_graph_entity_names`，V2 迁移建议 `kb_graph_entity_names_v2`）

定义位置：`processor/import_processor/nodes/node_import_kg.py`

| 字段名 | 数据类型 | 约束 / 维度 | 说明 |
| :--- | :--- | :--- | :--- |
| `pk` | `INT64` | Primary Key, `auto_id=True` | 三元组主键 |
| `head` | `VARCHAR` | `max_length=512` | 三元组主体 |
| `relation` | `VARCHAR` | `max_length=128` | 4 类标准关系之一（导致故障 / 排查步骤 / 适用配件/耗材 / 参数对比/依赖） |
| `tail` | `VARCHAR` | `max_length=1024` | 三元组客体 |
| `evidence` | `VARCHAR` | `max_length=2048` | 原文依据片段 |
| `content` | `VARCHAR` | `max_length=8192` | 拼接后的向量化语义文本 |
| `item_name` | `VARCHAR` | `max_length=512` | 关联商品/实体名 |
| `file_title` | `VARCHAR` | `max_length=1024` | 所属文档标题 |
| `tenant_id` | `VARCHAR` | `max_length=256` | 租户隔离标识 |
| `access_roles` | `ARRAY<VARCHAR(256)>` | `max_capacity=32` | 角色白名单 |
| `doc_version` | `VARCHAR` | `max_length=128` | 文档版本号 |
| `is_active` | `BOOL` | — | 生效标记 |
| `dense_vector` | `FLOAT_VECTOR` | `dim=1024` | 三元组稠密向量 |
| `sparse_vector` | `SPARSE_FLOAT_VECTOR` | — | 三元组稀疏向量 |

#### 统一向量索引策略（上述 3 个集合完全一致）

| 向量字段 | 索引类型 | 度量方式 | 核心参数 |
| :--- | :--- | :--- | :--- |
| `dense_vector` | `HNSW` | `COSINE` | `M=64`, `efConstruction=100` |
| `sparse_vector` | `SPARSE_INVERTED_INDEX` | `IP` | `inverted_index_algo="DAAT_MAXSCORE"` |

### 2.4 MongoDB 集合结构与 MinIO 存储结构

#### MongoDB 集合结构（数据库由 `MONGO_URL` / `MONGO_DB_NAME` 指定，`.env.example` 默认 `kb002`）

| 集合名 | 管理模块 | 核心字段 | 索引策略 | 容错与生命周期 |
| :--- | :--- | :--- | :--- | :--- |
| `kb_parent_docs` | `utils/clients/mongo_parent_store.py` | `parent_id`、`tenant_id`、`file_title`、`doc_version`、`parent_title`、`text`（回捞兼容 `content`）、`updated_at` | `[(parent_id, 1)]`（唯一索引）；`[(tenant_id, 1), (file_title, 1), (doc_version, 1)]` | 懒加载单例；连接超时 2000ms、Socket 超时 3000ms、失败后进入 60s 冷却期；按 `parent_id` 批量 upsert（`_BATCH_SIZE=500`）；新版本生效后按 `doc_version != active_version` 清理旧父块 |
| `kb_doc_registry` | `utils/clients/mongo_parent_store.py` | `tenant_id`、`file_title`、`doc_hash`（原始文件 SHA-256）、`active_version`、`updated_at` | `[(tenant_id, 1), (file_title, 1)]`（唯一复合索引） | 支撑入口前置去重（`check_doc_hash_unchanged`）与版本热切换登记（`update_active_doc_version`）；不可用时保守降级为允许重新入库 |
| `chat_message` | `utils/clients/mongo_history_utils.py` | `_id`（ObjectId）、`session_id`、`role`（`user` / `assistant`）、`text`、`rewritten_query`、`item_names`、`image_urls`、`ts`（秒级时间戳） | `[(session_id, 1), (ts, -1)]` | 模块加载期尝试预连接，失败降级为懒加载；`get_recent_messages` 默认按 `ts` 倒序取最近 `limit=10` 条后再 `reverse()` 恢复对话时序 |

#### MinIO 对象存储结构（`utils/clients/minio_utils.py`、`node_md_img.py`）

- **桶与访问策略**：单例初始化 `Minio` 客户端，目标桶 `MINIO_BUCKET_NAME`（`.env.example` 默认 `knowledge-base-files`）不存在时自动创建并配置公开只读桶策略（`Principal: AWS:*`，`Action: s3:GetObject`）。
- **对象路径布局**：
  - 清理旧图前缀：`{MINIO_IMG_DIR[1:]}/{stem}`（上传前先 `list_objects` + `remove_objects` 清空同文档旧图）。
  - 上传对象路径：`{MINIO_IMG_DIR}/{stem}/{image_name}`。
  - 外部访问 URL：`http://{endpoint}/{bucket_name}{minio_img_dir}/{stem}/{image_name}`。

### 2.5 语义缓存机制与 ACL 权限过滤规则

#### 语义缓存机制（`utils/cache/semantic_cache.py`）

- **双后端自动降级**：配置 `REDIS_URL` 且 `redis` 包可用、0.5s 探活成功时启用 Redis 后端；未配置、缺包或发生读写/连接异常时**永久降级**为进程内线程安全 LRU（`OrderedDict` + `RLock`），全程零异常外抛且 import 期零网络 I/O。
- **租户 + 角色物理隔离**：命名空间格式为 `f"{tenant}:{','.join(sorted(roles))}"`；对 `tenant` 和 `role` 中的 `:` 与 `,` 替换为 `_` 防止分隔符碰撞；空 `tenant` 回落 `'default'`，空 `roles` 回落 `{'public'}`。
- **相似度与容量策略**：纯 Python 余弦相似度计算（无 numpy 依赖），默认阈值 `DEFAULT_THRESHOLD = 0.96`，默认容量 `max_size = 500`，默认 TTL `ttl_seconds = 3600`。空白答案绝不写入缓存；命中返回 `{answer, citations, image_urls, score, cache_hit: True}`。
- **Redis 键设计与热切换精准失效**：
  - 条目键：`rag:semantic_cache:entries:{namespace}`（JSON 列表 + `setex` 过期）
  - 租户命名空间登记集合：`rag:semantic_cache:ns:{tenant}`（Redis Set）
  - 失效接口：`invalidate_tenant(tenant_id)` 同时清空进程内该租户所有条目，并依据登记集合精准删除该租户在 Redis 下的所有命名空间键（在 `node_import_milvus` 末端无条件触发，杜绝知识更新后的脏读）；另提供 `clear()` 全量清空。

#### ACL 权限前置过滤规则（`utils/clients/milvus_expr_builder.py`、`utils/escape_milvus_string_utils.py`）

统一入口函数：`build_milvus_filter(tenant_id='default', user_roles=None, item_names=None, only_active=True) -> str`。

所有查询（实体确认、普通向量检索、HyDE 检索、知识图谱检索）均强制在 Milvus 检索阶段执行前置表达式过滤，条件按严格顺序拼接：

| 顺序 | 过滤子句 | 是否强制 | 说明 |
| :--- | :--- | :--- | :--- |
| 1 | `tenant_id == "{safe_tenant}"` | 强制 | `None` 或空白回落 `DEFAULT_TENANT='default'`，禁止跨租户全量召回 |
| 2 | `is_active == true` | 强制（默认 `only_active=True`） | 过滤软删除或未生效版本 |
| 3 | `array_contains_any(access_roles, ["public", ...])` | 强制 | 支持 `None` / 逗号分隔字符串 / 任意可迭代对象，去空去重排序并强制注入 `PUBLIC_ROLE='public'` |
| 4 | `item_name in ["a", "b"]` | 可选 | 仅当 `item_names` 非空时拼入；去空去重保序 |

**防注入转义规则（`escape_milvus_string`）**：
- `None` 返回 `''`，非字符串强转 `str`；
- `\` 转义为 `\\`，`"` 转义为 `\"`；
- `\r`、`\n`、`\t` 替换为单个空格 `' '`；
- 所有用户可控值经 `_safe_quote` 转义后双引号包裹，彻底阻断引号截断与逻辑注入（如 `x" || true || "y`）。

---

## 3. 离线导入全链路详解

![[01_RAG_离线导入流程图.md]]

### 3.1 离线图拓扑与编排流程

定义文件：`processor/import_processor/main_graph.py`，编译产物：`kb_import_app`，入口节点：`node_entry`，出口：`END`。

**条件边路由（`route_after_entry`，源节点 `node_entry`）**：

| 优先级 | 判定条件 | 目标节点 | 说明 |
| :--- | :--- | :--- | :--- |
| 1 | `state.get('skip_import')` 为 `True` | `END` | 原始文件 SHA-256 未变化，命中前置去重直接短路 |
| 2 | `state.get('is_md_read_enabled')` 为 `True` | `node_md_img` | `.md` 文件跳过 PDF 解析，直接进入图片处理 |
| 3 | `state.get('is_pdf_read_enabled')` 为 `True` | `node_pdf_to_md` | `.pdf` 文件先经 MinerU 转 Markdown |
| 4 | 以上均不满足 | `END` | 文件路径为空或不支持的文件后缀 |

**主干静态边串联**：
`node_pdf_to_md` -> `node_md_img` -> `node_document_split` -> `node_item_name_recognition` -> `node_bge_embedding` -> `node_import_milvus` -> `node_import_kg` -> `END`

---

### 3.2 `node_entry` — 入口校验与前置去重节点

源码文件：`processor/import_processor/nodes/node_entry.py`

![[导入/01_入口校验与去重.md]]

#### 实现逻辑说明

作为离线导入唯一入口，本节点在触发 MinerU 解析、视觉摘要与向量化等高成本操作前完成格式分流、版本定界与前置去重。先按后缀区分 Markdown 直读与 PDF 解析分支（非法路径或不支持后缀直接告警终止），提取文档标题并归一化租户标识；再按 1MB 分块流式计算**原始文件字节**的 SHA-256 指纹（避免解析工具升级引发“假变更”），同时生成 12 位随机版本号并重置跳过标记。

随后持“租户 + 文档标题 + 指纹”查询 MongoDB 版本注册表：指纹未变则置为跳过，由入口路由直接短路至流程终点；计算指纹或查询数据库异常时均保守放行，绝不阻断正常导入。

- **输入字段**：`task_id`、`local_file_path`、`tenant_id`
- **输出写回**：`is_md_read_enabled`、`is_pdf_read_enabled`、`md_path`、`pdf_path`、`file_title`、`tenant_id`、`doc_hash`、`doc_version`、`skip_import`
- **外部依赖**：
  - MongoDB 文档版本注册表：`utils.clients.mongo_parent_store.check_doc_hash_unchanged`
  - 任务状态追踪：`utils.task_utils.add_running_task` / `add_done_task`
  - 本地文件系统：`open(local_file_path, 'rb')` 流式读取原始字节
- **内部执行步骤**：
  1. 登记 `node_entry` 运行状态。
  2. 校验 `local_file_path`，为空则告警并返回原 `state`。
  3. 按后缀分流：`.md` 置 `is_md_read_enabled=True`、`is_pdf_read_enabled=False`、`md_path=local_file_path`、`pdf_path=None`；`.pdf` 置 `is_pdf_read_enabled=True`、`is_md_read_enabled=False`、`pdf_path=local_file_path`、`md_path=None`；其他后缀告警直接返回。
  4. 提取 `file_title = Path(local_file_path).stem`。
  5. 通过 `_safe_tenant` 归一化 `tenant_id`（空值回落 `'default'`）。
  6. `_compute_file_sha256` 按 1MB 分块流式计算原始文件 SHA-256 写入 `doc_hash`。
  7. 生成本次入库版本号 `doc_version = uuid.uuid4().hex[:12]`，重置 `skip_import = False`。
  8. 调用 `_check_import_needed -> check_doc_hash_unchanged(tenant_id, file_title, doc_hash)`；若指纹未变化则置 `skip_import = True`。
  9. 登记 `node_entry` 完成状态并返回 `state`。
- **关键参数与阈值**：
  - `SHA256_READ_BLOCK_BYTES = 1048576`（1MB）
  - `DEFAULT_TENANT = 'default'`
  - `doc_version`：12 位十六进制 UUID
  - 支持文件后缀：`.md`、`.pdf`
- **异常与降级策略**：
  - `local_file_path` 为空或后缀不支持：记录 warning 并返回原 `state`（未调用 `add_done_task`，后续路由进入 `END`）。
  - SHA-256 读取异常：记录 error 并返回空串 `''`，跳过前置去重保守走完整入库。
  - 去重校验参数缺失或 MongoDB 查询异常：返回 `False`，保守判定需要入库，不阻断导入。

---

### 3.3 `node_pdf_to_md` — PDF 转 Markdown 节点（MinerU）

源码文件：`processor/import_processor/nodes/node_pdf_to_md.py`

![[导入/02_PDF转Markdown.md]]

#### 实现逻辑说明

本节点通过 MinerU 云端视觉语言模型将 PDF 转为保留标题层级、表格与图片的 Markdown 文档。先校验本地文件并准备输出目录，随后执行“申请预签名地址 -> 禁用系统代理直传文件（防额外请求头导致签名校验失败） -> 最长 600 秒、每 3 秒一次异步轮询”三段式交互；轮询遇网络抖动或 5xx 自动重试，遇不可恢复错误或解析失败则中止。

下载结果压缩包后，解压前先彻底清空同名旧目录防止残留污染，再按“与原文件同名 > 默认全量文件 > 首个匹配文件”的优先级选取主文档并统一重命名写回状态。

- **输入字段**：`task_id`、`pdf_path`、`local_dir`
- **输出写回**：`local_dir`、`md_path`
- **外部依赖**：
  - MinerU 云端 API：`POST {base_url}/file-urls/batch`、`GET {base_url}/extract-results/batch/{batch_id}`
  - 预签名存储：`requests.session().put` 上传 PDF、`requests.get` 下载结果 zip
  - 任务状态追踪：`add_running_task` / `add_done_task`
  - 本地文件系统：`Path.read_bytes` / `write_bytes` / `mkdir`、`shutil.rmtree` / `unpack_archive`
- **内部执行步骤**：
  1. 登记 `node_pdf_to_md` 运行状态。
  2. `step_1_validate_and_get_data`：校验 `pdf_path` 存在且为文件；`local_dir` 为空时默认回落为 `PROJECT_ROOT / 'output'` 并写回 `state['local_dir']`，自动递归创建目录。
  3. `step_2_upload_and_poll`：校验 `mineru_config`；`POST /file-urls/batch`（`model_version='vlm'`）申请上传地址与 `batch_id`；使用 `session.trust_env = False` 禁用系统代理 PUT 上传 PDF 字节；每 3 秒轮询 `GET /extract-results/batch/{batch_id}` 直至 `state == 'done'` 取得 `full_zip_url`。
  4. `step_3_download_and_extract`：下载结果 zip 保存为 `{stem}_result.zip`；若解压目录 `{local_dir}/{stem}` 已存在则先 `rmtree` 清空后重建并 `unpack_archive` 解压；递归查找 `*.md`，按优先级 `{stem}.md > full.md (忽略大小写) > md_file_list[0]` 选取并重命名为 `{stem}.md`。
  5. 写回 `state['md_path']`（`Path` 对象），登记完成并返回 `state`。
- **关键参数与阈值**：
  - 默认输出目录：`PROJECT_ROOT / 'output'`
  - `model_version = 'vlm'`，`session.trust_env = False`
  - 轮询总超时 `timeout = 600` 秒，轮询间隔 `interval_time = 3` 秒
  - 结果 zip 下载超时 `timeout = 60` 秒
- **异常与降级策略**：
  - `pdf_path` 非法或 `mineru_config.api_key` / `base_url` 缺失：抛 `ValueError` 中止。
  - 申请上传地址非 200 / `code != 0` / 缺字段 / PUT 上传非 200 / `state == 'failed'` / `full_zip_url` 为空 / 下载 zip 非 200 / 解压无 `.md` 文件：抛 `RuntimeError`。
  - 轮询总耗时超过 600 秒：抛 `TimeoutError`。
  - 轮询网络异常或返回 HTTP 5xx：记录 warning 并 `sleep(3)` 重试。

---

### 3.4 `node_md_img` — Markdown 图片识别与图床替换节点

源码文件：`processor/import_processor/nodes/node_md_img.py`

![[导入/03_MD图片处理.md]]

#### 实现逻辑说明

本节点实现“图片语义文本化 + 图片资源图床化”，弥补纯文本检索无法理解插图及本地图片不可在线渲染的短板。以 UTF-8 读取全文后若同级图片目录不存在或为空，直接结清进度并提前短路，防止前端状态卡死。

存在图片时依次执行：正则扫描正文引用的合法图片并截取前后各 100 字上下文；转 Base64 结合上下文调用视觉大模型生成摘要并执行接口限流；在 MinIO 先清理该文档旧图（显式遍历惰性删除结果触发清理）再逐张上传获取公开链接（单图失败跳过）；最后以匿名回调安全替换正文为带摘要的图床链接（防斜杠被正则误解析）并落盘备份新文档。

- **输入字段**：`task_id`、`md_path`
- **输出写回**：`md_content`、`md_path`
- **外部依赖**：
  - 视觉大模型：`utils.lm.lm_utils.get_llm_client(model=lm_config.vl_model) | StrOutputParser()`
  - Prompt：`utils.load_prompt.load_prompt('image_summary', ...)`
  - API 限流：`utils.rate_limit_utils.apply_api_rate_limit()`
  - MinIO：`utils.clients.minio_utils.get_minio_client`（`list_objects`、`remove_objects`、`fput_object`）
  - 任务状态追踪与本地文件系统
- **内部执行步骤**：
  1. 登记 `node_md_img` 运行状态。
  2. `step_1_validate_and_get_data`：校验 `md_path` 存在，UTF-8 读取全文写入 `state['md_content']`，定位 `md_path_obj.parent / 'images'`。
  3. 若 `images` 目录不存在或为空，直接调用 `add_done_task` 并提前返回 `state`（短路防进度卡死）。
  4. `step_2_scan_images`：遍历 `images` 目录，过滤合法图片后缀并正则匹配 MD 中的图片引用，截取匹配位置前后各 100 字符作为上下文。
  5. `step_3_image_summary`：逐张将图片 Base64 编码，加载 `image_summary` Prompt 构造多模态 `HumanMessage` 调用 VL 模型生成摘要，每次调用后执行 `apply_api_rate_limit()`。
  6. `step_4_upload_images_get_url`：先清理 MinIO 中该文档旧图片（`list_objects` + `remove_objects`），再逐张 `fput_object` 上传并拼接外部 HTTP URL。
  7. `step_5_md_content_image_replace`：正则替换原图标记为 `![{image_summary}]({image_url})`。
  8. `step_6_backup_new_md_content`：写出替换后的 `{stem}_new.md` 备份文件。
  9. 更新 `state['md_content']` 与 `state['md_path']`，登记完成并返回。
- **关键参数与阈值**：
  - `IMAGE_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp'}`
  - 上下文窗口：前 100 字符 + 后 100 字符
  - 视觉模型：`lm_config.vl_model`
  - MinIO 路径：`{minio_config.minio_img_dir}/{stem}/{image_name}`，桶：`minio_config.bucket_name`
- **异常与降级策略**：
  - `md_path` 缺失抛 `RuntimeError`，文件不存在抛 `FileNotFoundError`。
  - 非支持后缀或未在 MD 正文引用的图片：warning 跳过。
  - MinIO 旧图清理失败：遍历错误生成器记录 warning 并继续上传新图。
  - 单张图片 `fput_object` 异常：warning 跳过该图（替换阶段对应 `image_url_dict.get(image_name)` 将为 `None`）。

---

### 3.5 `node_document_split` — 文档父子切分与表格防腰斩节点

源码文件：`processor/import_processor/nodes/node_document_split.py`

![[导入/04_文档切分.md]]

#### 实现逻辑说明

本节点将 Markdown 全文构建为“父章节完整存 + 子切片精细切 + 表格防腰斩”的父子双层结构。先统一换行符并归一化租户、角色白名单（强制含公共角色）与版本号，再逐行扫描维护 H1–H6 标题栈，同时保护围栏代码块、保留单个空行分隔相邻表格，并将首章前孤儿行并入第一章（无标题文档整体落为单章）。

随后按固定规则为每章生成唯一父块编号并分离表格与正文：**表格防腰斩**——不超过 2500 字整表保留，超长则仅在行边界切分且每块复制前 2 行表头；**正文精细切分**——按目标 600 字、重叠 50 字递归切分，仅合并同章短文本碎片（小于 400 字且合并后不超 1000 字，表格不参与）。最后备份子块 JSON，并**抢在向量入库前**将完整父块持久化至 MongoDB（异常降级不阻断主链路），保障 Small-to-Big 无空窗回捞。

- **输入字段**：`task_id`、`md_content`、`file_title`、`md_path`、`tenant_id`、`access_roles`、`doc_version`
- **输出写回**：`md_content`、`file_title`、`chunks`、`parent_docs`、`tenant_id`、`access_roles`、`doc_version`
- **外部依赖**：
  - `langchain_text_splitters.RecursiveCharacterTextSplitter`
  - MongoDB 父块存储：`utils.clients.mongo_parent_store.save_parent_docs`
  - 任务状态追踪与本地文件系统（兜底读 `md_path`、备份 `{stem}.json`）
- **内部执行步骤**：
  1. 登记 `node_document_split` 运行状态。
  2. `step_1_validate_get_data`：校验或兜底读取 `md_content` 与 `file_title`，统一换行符 `\r\n` / `\r` -> `\n`。
  3. 归一化治理字段：`tenant_id`（`_safe_tenant`）、`access_roles`（`_normalize_access_roles`，强制含 `'public'`）、`doc_version`（缺省生成 12 位 uuid）。
  4. `step_2_split_document_by_title`：逐行扫描，保护 ```` ``` ```` / `~~~` 代码块、保留相邻表格间单个空行分隔、维护 H1–H6 多级标题栈与首章前孤儿行缓存，产出章节块列表 `title_chunks`。
  5. `step_3_build_parent_child_chunks`：
     - 为每章生成唯一 `parent_id`：`{tenant_id}_{file_title}_{doc_version}_p{chapter_index}`。
     - `split_chapter_segments` 按表格行（`^\s*\|`）与普通正文拆分片段。
     - **表格防腰斩（`split_table_block`）**：`<= 2500` 字符整表保留；超长表格按行切分且每个子块强制复制前 2 行表头。
     - **正文切分与短块合并**：正文走 `RecursiveCharacterTextSplitter(chunk_size=600, chunk_overlap=50)`；`_merge_short_text_chunks` 仅合并同章节相邻短文本块（`< 400` 且合并后 `<= 1000`，表格绝不参与合并）。
     - 回填 `part` / `title` / `parent_id` / `tenant_id` / `doc_version` / `access_roles` 并构造 `parent_docs`。
  6. `step_4_padding_chunks_metadata`：兜底补齐 `parent_title` / `part`，对缺失 `parent_id` 或 `doc_version` 的子块显式 warning。
  7. `step_5_backup_chunks_json`：将子块列表写入 `{md_path.parent}/{md_path.stem}.json` 备份。
  8. `step_6_persist_parent_docs`：调用 `save_parent_docs` 将父块先于子向量持久化至 MongoDB，保障 Small-to-Big 无空窗。
  9. 回写状态，登记完成并返回。
- **关键参数与阈值**：
  - `CHUNK_SIZE = 600`、`CHUNK_OVERLAP = 50`、`CHUNK_MIN = 400`、`CHUNK_MAX_SIZE = 1000`
  - 分隔符：`['\n\n', '\n', '。', '！', '？', '；', '，', ' ']`
  - `TABLE_CHUNK_MAX_CHARS = 2500`、`TABLE_HEADER_LINE_COUNT = 2`
  - 正则：`TABLE_LINE_RE = r'^\s*\|'`，标题正则 `r'^#{1,6}\s.+'`
- **异常与降级策略**：
  - `md_content` 为空自动回退读 `md_path`，两者均不可用抛 `ValueError`。
  - 全文无 H1–H6 标题时，所有孤儿行以 `file_title` 为标题落成单个章节块。
  - 仅含表头无数据行或单行超长的表格：整表/单行带表头独立成块，绝不截断行内内容。
  - `save_parent_docs` 异常捕获记录 error 并降级继续，绝不阻断入库主链路。

---

### 3.6 `node_item_name_recognition` — 核心主体/商品名称识别与入库节点

源码文件：`processor/import_processor/nodes/node_item_name_recognition.py`

![[导入/05_主体识别.md]]

#### 实现逻辑说明

本节点为入库文档提炼统一的“核心商品/主体名称”，既回填至全部切片供上下文增强与在线过滤，也写入独立的 Milvus 实体集合支撑在线实体确认、反问与拒答。先读取切片（为空时从本地 JSON 备份恢复），取前 5 个切片截断至 2000 字交由大模型提取主体名，识别为空则回落为文档标题。

写库前强制执行**存量结构兼容性校验**：集合不存在则按含 5 项治理字段及 HNSW/稀疏双索引的新结构自动创建；已存在但缺治理字段时立即报错并提示迁移 V2 集合，防止跨租户串数据。写入遵循**无空窗热切换**：经 BGE-M3 生成双路向量后先插入新版本激活记录并刷盘，确认刷盘成功后才用转义表达式清理同租户同文档的旧版本记录（刷盘失败则跳过删旧）。

- **输入字段**：`task_id`、`chunks`、`file_title`、`md_path`、`tenant_id`、`access_roles`、`doc_version`
- **输出写回**：`chunks`、`file_title`、`item_name`、`tenant_id`、`access_roles`、`doc_version`
- **外部依赖**：
  - 对话 LLM：`get_llm_client() | StrOutputParser()`，Prompt：`item_name_recognition`
  - Embedding：`utils.lm.embedding_utils.generate_embeddings([item_name])`
  - Milvus：`get_milvus_client`（集合 `milvus_config.item_name_collection`）
  - 任务状态追踪与本地备份 `{md_path.stem}.json`
- **内部执行步骤**：
  1. 登记运行状态。
  2. `step_1_validate_and_get_data`：获取 `chunks`（为空时从同目录 `{md_path.stem}.json` 恢复并回写）与 `file_title`（为空取 `md_path.stem`）。
  3. `step_2_call_llm_return_item_name`：取前 5 个切片拼接 `'标题：...，内容：...\n'` 并截断至 2000 字符，加载 `item_name_recognition` Prompt 调用 LLM 提取 `item_name`（为空回落 `file_title`）。
  4. `step_3_padding_item_name_to_chunks`：原地为每个 chunk 写入 `item_name`。
  5. 归一化治理字段 `tenant_id`、`access_roles`、`doc_version`（依次回退 `state -> chunks[0] -> 新 uuid`）。
  6. `step_4_prepared_item_name_collection`：校验 `item_name_collection`；已存在则 `_assert_governance_schema` 校验 5 个治理字段；不存在则创建带治理字段与 HNSW/稀疏双索引的集合。
  7. `step_5_insert_item_name_data`：生成 `item_name` 双路向量，按无空窗热切换顺序执行：`insert` 新版本（`is_active=True`）-> `flush` 确认 -> 用 `escape_milvus_string` 构造表达式 `delete` 同租户同文件旧版本（`doc_version != 新版本`）。
  8. 回写状态，登记完成并返回。
- **关键参数与阈值**：
  - `ITEM_NAME_CONTEXT_CHUNK_K = 5`、`ITEM_NAME_CONTEXT_TOTAL_MAX_CHARS = 2000`
  - `GOVERNANCE_SCHEMA_FIELDS = ('parent_id', 'tenant_id', 'access_roles', 'doc_version', 'is_active')`
- **异常与降级策略**：
  - `chunks` 与备份 JSON 均不可用抛 `ValueError`。
  - LLM 识别为空回落 `file_title`。
  - Milvus 不可用或存量集合缺失任一治理字段：抛 `RuntimeError`（含迁移至 `kb_item_names_v2` 指引）中止入库。
  - 新版本 `flush` 异常：记录 error 直接返回，跳过旧版本删除避免检索空窗；`doc_version` 为空跳过旧版本删除；旧版本 `delete` 异常仅记录 error 不影响主链路。

---

### 3.7 `node_bge_embedding` — BGE-M3 批量双路向量化节点（Contextual Chunking）

源码文件：`processor/import_processor/nodes/node_bge_embedding.py`

![[导入/06_BGE双路向量化.md]]

#### 实现逻辑说明

本节点将切片批量编码为 BGE-M3 稠密 + 稀疏双路向量，支撑在线语义与关键词混合检索（切片为空时支持从本地 JSON 备份恢复并补齐治理字段）。为避免孤立短切片或表格片段脱离语境引发跨商品串味，编码前按**上下文前缀增强**策略动态拼装“商品 + 文档 + 章节 + 内容”文本（不污染原存储正文）。

推理阶段按每批 16 条攒批调用向量服务以平衡吞吐与显存；每批返回后严格校验稠密、稀疏向量条数与批次长度完全一致，不匹配立即报错中止以杜绝向量错位入库。

- **输入字段**：`task_id`、`chunks`、`md_path`、`item_name`、`tenant_id`、`doc_version`、`access_roles`
- **输出写回**：`chunks`、`embeddings_content`
- **外部依赖**：
  - BGE-M3 Embedding 服务：`utils.lm.embedding_utils.generate_embeddings(content_list)`
  - 任务状态追踪与本地备份 `{md_path.stem}.json`
- **内部执行步骤**：
  1. 登记运行状态。
  2. `step_1_validate_and_get_data`：获取 `chunks`；为空时从 `{md_path.stem}.json` 恢复并补齐治理字段后写回 `state['chunks']`。
  3. `step_2_batch_generate_vector`：按 `EMBEDDING_BATCH_SIZE = 16` 分批，对每条切片调用 `build_contextual_embedding_text` 构造 Contextual Chunking 文本，批量调用 `generate_embeddings` 获取 `dense` / `sparse` 向量，校验返回条数与批次长度严格一致后原地写入 `dense_vector` 与 `sparse_vector`。
  4. 写回 `state['embeddings_content'] = chunks`，登记完成并返回。
- **关键参数与阈值**：
  - `EMBEDDING_BATCH_SIZE = 16`
  - Contextual Chunking 模板：
    ```text
    【商品】{item_name}
    【文档】{file_title}
    【章节】{parent_title}
    【内容】{content}
    ```
- **异常与降级策略**：
  - `chunks` 为空降级读 `{md_path.stem}.json` 并补齐默认治理字段；备份不存在抛 `ValueError`。
  - `len(dense_list) != len(current_chunks)` 或 `len(sparse_list) != len(current_chunks)`：立即抛 `ValueError` 中止，杜绝向量错位入库。

---

### 3.8 `node_import_milvus` — 切片向量入库与无空窗热切换节点（Milvus）

源码文件：`processor/import_processor/nodes/node_import_milvus.py`

![[导入/07_Milvus入库热切换.md]]

#### 实现逻辑说明

本节点负责将向量化切片写入 Milvus，并协同 MongoDB 与语义缓存完成**四步无空窗热切换**。入库前先校验集合治理字段（不兼容则拦截），过滤非法或缺失向量的切片，统一覆写归一化租户、角色白名单（最多 16 个，强制含公共角色）、版本号与激活标记，并对超长文本字段做防御式截断。

热切换流程为：先整批插入新版本并刷盘确认；**仅当刷盘成功**时，依次用转义表达式删除 Milvus 同租户同文档旧向量、清理 MongoDB 旧父块并更新版本注册表（刷盘失败则三者一律跳过，既防检索空窗又确保下次重传完整重跑）；最后无论刷盘是否确认，均**无条件**失效该租户全部语义缓存（Redis + 本地 LRU）杜绝脏读。所有清理与失效操作均独立容错，不阻断主链路。

- **输入字段**：`task_id`、`embeddings_content`、`tenant_id`、`access_roles`、`doc_version`、`file_title`、`doc_hash`
- **输出写回**：`tenant_id`、`access_roles`、`doc_version`、`file_title`
- **外部依赖**：
  - Milvus：`get_milvus_client`（集合 `milvus_config.chunks_collection`）
  - MongoDB：`cleanup_old_parent_docs`、`update_active_doc_version`
  - 语义缓存：`utils.cache.semantic_cache.semantic_cache.invalidate_tenant`
  - 任务状态追踪
- **内部执行步骤**：
  1. 登记运行状态。
  2. `step_1_validate_and_get_data`：校验 `embeddings_content` 非空。
  3. 归一化治理字段：`tenant_id`、`access_roles`（截断至 `ARRAY_MAX_CAPACITY = 16`）、`doc_version`、`file_title`、`doc_hash`。
  4. `step_2_prepared_chunks_collection`：检查 `chunks_collection`；已存在则 `_assert_governance_schema` 校验 5 个治理字段；不存在则建表并建双路向量索引。
  5. `step_3_insert_new_version`（热切换 1/4）：过滤非法或缺少双路向量的切片，统一覆盖治理字段并置 `is_active = True`，对超长 VARCHAR 字段按 `FIELD_MAX_LENGTHS` 执行防御式截断，批量 `insert` 后 `flush` 确认。
  6. 若 `flush` 成功，依次执行：
     - `step_4_cleanup_old_versions`（热切换 2/4）：转义表达式 `delete` 同租户同文件旧版本向量；
     - `step_5_cleanup_old_parent_docs`：清理 MongoDB 旧版本父块；
     - `step_6_update_doc_registry`（热切换 3/4）：更新 MongoDB 文档版本注册表。
  7. `step_7_invalidate_semantic_cache(tenant_id)`（热切换 4/4）：**无条件**失效该租户全部语义缓存，杜绝旧答案脏读。
  8. 回写治理字段，登记完成并返回。
- **关键参数与阈值**：
  - `GOVERNANCE_SCHEMA_FIELDS = ('parent_id', 'tenant_id', 'access_roles', 'doc_version', 'is_active')`
  - `FIELD_MAX_LENGTHS = {'content': 65535, 'title': 512, 'parent_title': 512, 'file_title': 512, 'item_name': 512, 'parent_id': 1024}`
  - `ARRAY_MAX_CAPACITY = 16`，`ARRAY_ELEMENT_MAX_LENGTH = 128`
- **异常与降级策略**：
  - `embeddings_content` 为空抛 `ValueError`；过滤后无任何合法切片抛 `RuntimeError`。
  - 存量集合缺治理字段抛 `RuntimeError`（提示迁移至 `kb_chunks_v2`）。
  - 新版本 `flush` 失败：跳过旧向量清理、旧父块清理与版本注册表更新（避免检索空窗且确保下次重传仍完整入库），但 `step_7` 语义缓存失效仍无条件执行。
  - 旧向量删除、旧父块清理、版本注册、缓存失效均独立 `try/except` 降级，异常仅记日志不阻断主链路。

---

### 3.9 `node_import_kg` — 离线知识图谱三元组抽取与入库节点（增强通道）

源码文件：`processor/import_processor/nodes/node_import_kg.py`

![[导入/08_知识图谱入库.md]]

#### 实现逻辑说明

作为串联在切片入库后的**增强型图谱通道**，本节点从切片中抽取结构化三元组并写入 Milvus 图谱集合，支撑在线多商品对比、故障排查与配件依赖检索。节点采用顶层强容错隔离，任何配置、模型或写库异常均仅记日志并原样返回状态，绝不阻塞主导入流程。

集合核验确认 13 项必填字段齐全（缺失则安全跳过）后，逐切片截断至 4000 字调用 JSON 模式大模型抽取三元组，经噪声剥离、4 类标准关系收敛（导致故障、排查步骤、适用配件/耗材、参数对比/依赖）、全局去重及单块上限 16 条清洗；随后按 UTF-8 字节上限截断并拼装图谱文本，每批 16 条经 BGE-M3 生成双路向量（整批失败回退逐条重试），最后按“先插新刷盘、再带权限与转义条件删旧”完成无空窗更新。

- **输入字段**：`task_id`、`chunks`、`embeddings_content`、`file_title`、`item_name`、`tenant_id`、`access_roles`、`doc_version`
- **输出写回**：无（原样返回 `state`）
- **外部依赖**：
  - 对话 LLM：`get_llm_client(json_mode=True) | StrOutputParser()`，Prompt：`kg_triple_extract`
  - BGE-M3 Embedding：`generate_embeddings`
  - Milvus：`get_milvus_client`（集合 `milvus_config.entity_name_collection`）
  - 安全过滤构造器：`utils.clients.milvus_expr_builder.build_milvus_filter`
  - 任务状态追踪
- **内部执行步骤**：
  1. 容错登记运行状态。
  2. `step_1_validate_and_get_data`：优先取 `chunks`（为空回退 `embeddings_content`），校验 `file_title` 非空并补齐治理上下文 `ctx`。
  3. `step_2_prepared_kg_collection`：校验 `entity_name_collection`；存在则校验 13 个 `KG_REQUIRED_FIELDS`；不存在则建表并建双路向量索引。
  4. `step_3_extract_triples_from_chunks`：初始化 `json_mode=True` 的 LLM，逐切片截断至 4000 字符并加载 `kg_triple_extract` Prompt 抽取三元组，经 `_extract_json_object`、`_normalize_relation`（严格收敛至 4 类标准关系）与 `_normalize_triples`（全局去重、单切片上限 16 条）清洗。
  5. `step_4_vectorize_kg_rows`：按 UTF-8 字节上限 `_clip` 截断各字段，拼装 `【主体】【关系】【客体】【依据】【商品】【文档】` 文本，按批次 16 批量生成双路向量（整批失败回退逐条重试）。
  6. `step_5_insert_and_switch_version`：先 `insert` 新版本（`is_active=True`）并尝试 `flush`，成功后调用 `build_milvus_filter(only_active=False)` + `escape_milvus_string` 构造表达式 `delete` 旧版本。
  7. `finally` 块容错登记完成状态并返回原 `state`。
- **关键参数与阈值**：
  - `KG_CHUNK_TEXT_MAX_CHARS = 4000`、`KG_MAX_TRIPLES_PER_CHUNK = 16`、`KG_EMBED_BATCH_SIZE = 16`
  - `KG_ALLOWED_RELATIONS = ('导致故障', '排查步骤', '适用配件/耗材', '参数对比/依赖')`
  - UTF-8 字节上限：`head=512`、`relation=128`、`tail=1024`、`evidence=2048`、`content=8192`、`item_name=512`、`file_title=1024`、`tenant_id=256`、`doc_version=128`、`access_roles` 元素 `256` / `max_capacity=32`
- **异常与降级策略**：
  - **全节点顶层 `try/except/finally` 强隔离**：作为增强通道，任何异常仅记录 error 并安全返回原 `state`，绝不阻塞主导入流程。
  - 配置缺失、集合缺字段、LLM 失败、单切片 JSON 解析失败、关系不合法、单条向量化失败或旧版本删除失败均逐级局部跳过或安全降级。

---

## 4. 在线查询全链路详解

![[02_RAG_在线查询流程图.md]]

### 4.1 在线图拓扑、路由条件边、并行扇出/汇合与反思重检机制

定义文件：`processor/query_processor/main_graph.py`，编译产物：`query_app = builder.compile()`，入口节点：`node_item_name_confirm`。

#### 条件边汇总

| 源节点 | 路由函数 | 分支目标与触发条件 |
| :--- | :--- | :--- |
| `node_item_name_confirm` | `after_node_item_name_confirm` | `state.get('answer')` 非空 -> `node_answer_output`（反问或拒答短路）；为空 -> `node_intent_router` |
| `node_intent_router` | `after_node_intent_router` | `state.get('answer')` 非空或 `route_mode == 'cache_hit'` -> `node_answer_output`（缓存命中短路）；否则并行扇出 `list(SEARCH_CHANNELS)` 四路检索 |
| `node_rerank` | `after_node_rerank` | `should_retry(state)` 为 `True`（无既有答案、非 `cache_hit`、`retry_count < 1` 且 `top_rerank_score < 0.40`）-> `node_query_expand_retry`；否则 -> `node_answer_output` |
| `node_query_expand_retry` | `after_node_query_expand_retry` | 无条件重新并行扇出 `list(SEARCH_CHANNELS)` 四路检索（此时 `route_mode='standard'`，KG 通道零开销跳过） |

#### 并行扇出与两级多起点汇聚

- **并行扇出目标（`SEARCH_CHANNELS`）**：`node_search_embedding`、`node_search_embedding_hyde`、`node_web_search_mcp`、`node_query_kg`。
- **一级汇聚（`node_rrf`）**：多起点普通边 `[node_search_embedding, node_search_embedding_hyde] -> node_rrf`（Web 与 KG 不参与 RRF）。
- **二级汇聚（`node_rerank`）**：多起点普通边 `[node_rrf, node_web_search_mcp, node_query_kg] -> node_rerank`。
- **终结边**：`node_answer_output -> END`。

#### Agentic 反思重检回路与硬熔断

- **回路路径**：`node_rerank` -> `node_query_expand_retry` -> `SEARCH_CHANNELS (4 路并行)` -> `node_rrf` -> `node_rerank`。
- **熔断机制**：`MAX_RETRY_COUNT = 1`；重检节点（含异常分支）强制执行 `retry_count += 1`，第二轮精排后 `should_retry` 恒为 `False`，彻底杜绝死循环。

---

### 4.2 `node_item_name_confirm` — 核心商品/实体名称确认与问题改写节点

源码文件：`processor/query_processor/nodes/node_item_name_confirm.py`

![[查询/01_实体确认与问题改写.md]]

#### 实现逻辑说明

作为在线查询入口，本节点负责多轮指代消解与商品实体对齐。先校验会话与问题非空，拉取 MongoDB 中含主体名的有效历史（自动滤掉历史反问/拒答轮次，助手回复截断至 50 字），调用 JSON 模式大模型一次输出候选主体与独立改写问题。

随后对候选主体生成 BGE-M3 双路向量，在 Milvus 实体集合上附加前置 ACL 过滤，以 0.4 稠密 / 0.6 稀疏偏重关键词的权重混合检索，并按双阈值裁决：单实体达到 0.70 取第 1 名确认，落在 0.60–0.70 取前 2 名待选。按“确认 > 待选 > 空”更新状态（仅待选写反问、全空写拒答，由条件边直接短路至答案输出），最后全分支统一将本轮用户消息写入 MongoDB。

- **输入字段**：`session_id`、`original_query`、`is_stream`、`tenant_id`、`user_roles`
- **输出写回**：`rewritten_query`、`item_names`、`answer`
- **外部依赖**：MongoDB 历史读写（`get_recent_messages`、`save_chat_message`）、LLM JSON Mode（`rewritten_query_and_itemnames`）、BGE-M3 Embedding、Milvus `item_name_collection` 混合检索 + `build_milvus_filter`、任务状态追踪
- **内部执行步骤**：
  1. 登记运行状态；`step_1` 校验 `session_id` 与 `original_query` 非空。
  2. `step_2` 查询 MongoDB 历史对话，仅保留 `item_names` 非空的有效记录。
  3. `step_3` 拼接历史对话（assistant 文本截取前 50 字符），加载 `rewritten_query_and_itemnames` 模板调用 `get_llm_client(json_mode=True) | JsonOutputParser()` 提取 `item_names` 与 `rewritten_query`。
  4. 若提取到 `item_names`，`step_4` 构造 ACL 过滤 `expr`，生成稠密/稀疏向量并在 `item_name_collection` 逐一执行 `hybrid_search`。
  5. `step_5` 按阈值将候选划分为 `confirmed`（`>= 0.70`，取前 1）与 `option`（`[0.60, 0.70)`，取前 2）。
  6. `step_6` 按 `confirmed > option > 空` 优先级写回状态：命中 `confirmed` 则写入 `rewritten_query`/`item_names` 继续；仅命中 `option` 则写反问多选一话术至 `answer`；均为空则写拒答话术至 `answer`。
  7. `step_7` 调用 `save_chat_message` 保存用户消息至 MongoDB；登记完成并返回完整 `state`。
- **关键参数与阈值**：
  - `ITEM_NAME_CONFIRM_THRESHOLD = 0.70`、`ITEM_NAME_CANDIDATE_THRESHOLD = 0.60`
  - `ITEM_NAME_CONFIRMED_TOPK = 1`、`ITEM_NAME_OPTIONS_TOPK = 2`
  - 混合检索：`ranker_weights = (0.4, 0.6)`、`norm_score = True`、`limit = 20`；历史 assistant 截断 50 字符
- **异常与降级策略**：
  - `session_id` 或 `original_query` 为空抛 `ValueError`。
  - LLM 返回缺字段时 `item_names` 默认 `[]`、`rewritten_query` 回退 `original_query`。
  - 单主体 Milvus 检索异常捕获降级为空候选 `[]`；异常分值兜底为 `0.0`。

---

### 4.3 `node_intent_router` — 前置意图路由与语义缓存节点

源码文件：`processor/query_processor/nodes/node_intent_router.py`

![[查询/02_意图路由与语义缓存.md]]

#### 实现逻辑说明

本节点位于实体确认后、四路检索前，统筹“计时打点、单次编码复用、语义缓存短路与意图路由”。启动时先记录端到端起始时间，若上游无既有答案，则调用一次 BGE-M3 计算 1024 维问题稠密向量并暂存（供下游答案节点复用回写缓存）。

接着按“租户 + 角色”隔离查询语义缓存（Redis 优先、LRU 兜底，默认阈值 0.96）：命中且答案非空即标记缓存命中，直达答案输出跳过全部检索与生成；未命中则执行零大模型开销的规则路由，按**深度图谱**（多商品或对比/故障/配件词）> **快车道**（不超过 24 字的单点参数问句，跳过 HyDE/联网/图谱）> **标准模式**分类。任意旁路异常均安全降级为标准模式，且绝不改写租户与角色权限。

- **输入字段**：`session_id`、`is_stream`、`rewritten_query`、`original_query`、`tenant_id`、`user_roles`、`answer`、`route_mode`、`item_names`
- **输出写回**：`route_mode`、`query_dense_vector`、`answer`、`citations`、`image_urls`
- **外部依赖**：BGE-M3 Embedding（单次生成问题稠密向量）、`semantic_cache.lookup`、`tracing.mark_query_start`、任务状态追踪
- **内部执行步骤**：
  1. 登记运行状态，调用 `mark_query_start(session_id)` 记录端到端起始时间戳。
  2. `step_1` 读取问题（优先 `rewritten_query` 回退 `original_query`）与治理字段；若上游 `answer` 已有值则直接跳过。
  3. `step_2` 调用 `generate_embeddings([query])` 提取 `dense[0]` 转为 `list[float]` 写入 `query_dense_vector`（供缓存查询及下游答案节点缓存回写复用）。
  4. `step_3` 调用 `semantic_cache.lookup(tenant_id, user_roles, dense_vec)`；命中且答案非空时直接返回 `route_mode='cache_hit'` 及缓存的 `answer` / `citations` / `image_urls`。
  5. `step_4` 调用纯函数 `classify_route_mode(query, item_names)` 按优先级 **`deep_kg > fast > standard`** 分类路由模式并返回增量字典。
  6. `finally` 登记完成状态。
- **路由规则与阈值**：
  - `deep_kg`：`len(item_names) >= 2`（`MULTI_ITEM_DEEP_KG_COUNT = 2`）或命中深度图谱关键词。
  - `fast`：去空白字符数 `<= 24`（`FAST_MAX_QUERY_CHARS = 24`）且命中 `FAST_PARAM_KEYWORDS` 且不含 `FAST_MULTI_INTENT_KEYWORDS`。
  - `standard`：其余默认场景。
  - 语义缓存默认阈值 `0.96`、TTL `3600s`、LRU 上限 `500`。
- **异常与降级策略**：
  - 向量化或缓存查询异常均降级为未命中继续正常检索；节点内任何未捕获异常返回 `route_mode='standard'` 的安全增量字典，绝不中断问答，且严禁改写或清空 `tenant_id` / `user_roles`。

---

### 4.4 `node_search_embedding` — 本地知识库向量混合检索节点

源码文件：`processor/query_processor/nodes/node_search_embedding.py`

![[查询/03_本地向量混合检索.md]]

#### 实现逻辑说明

本节点是所有非缓存模式下均会执行的核心基础召回通道，直接基于改写问题从 Milvus 切片集合检索相关知识片段。改写问题为空时告警降级为空列表，而主体列表为空属合法场景（如实体未锁定或重检放宽过滤），照常执行检索。

编码阶段经 BGE-M3 生成稠密与稀疏双路向量，强制构造前置 ACL 表达式（租户隔离 + 仅查生效版本 + 角色白名单，有主体时追加商品过滤），以 0.5/0.5 均衡权重与分值归一化混合检索 Top-20 切片及父块回捞所需元数据。结果扁平化补齐分值与来源标记后仅以单键增量返回（避免 LangGraph 并行扇出写冲突），任意异常均局部降级为空。

- **输入字段**：`session_id`、`is_stream`、`item_names`、`rewritten_query`、`tenant_id`、`user_roles`
- **输出写回**：`embedding_chunks`
- **外部依赖**：BGE-M3 Embedding、`build_milvus_filter(only_active=True)`、Milvus `chunks_collection` 混合检索、任务状态追踪
- **内部执行步骤**：
  1. 登记运行状态；`step_1` 读取 `item_names`（默认 `[]`）与 `rewritten_query`。
  2. `step_2` 调用 `generate_embeddings([rewritten_query])` 生成稠密+稀疏向量，调用 `build_milvus_filter(tenant_id, user_roles, item_names, only_active=True)` 构建强制 ACL 过滤表达式，在 `chunks_collection` 执行 `hybrid_search`。
  3. `step_3` 扁平化结果，注入 `score = item['distance']` 与 `type = 'milvus'`。
  4. 登记完成并返回 `{'embedding_chunks': embedding_chunks}`。
- **关键参数与阈值**：
  - `ranker_weights = (0.5, 0.5)`、`norm_score = True`、`limit = 20`（稠密 `COSINE` + 稀疏 `IP`）
  - `output_fields = ['chunk_id', 'content', 'title', 'parent_title', 'parent_id', 'file_title', 'item_name', 'part']`
- **异常与降级策略**：
  - `rewritten_query` 为空仅告警降级返回 `[]`；`item_names` 为空合法（适配实体未锁定或反思重检放宽场景），仍强制执行 `tenant_id + is_active + access_roles` 过滤。
  - 向量化或 Milvus 异常捕获降级返回 `[]`，不中断主链路。

---

### 4.5 `node_search_embedding_hyde` — HyDE 假设性文档向量增强检索节点

源码文件：`processor/query_processor/nodes/node_search_embedding_hyde.py`

![[查询/04_HyDE假设检索.md]]

#### 实现逻辑说明

本节点通过 **HyDE（假设性文档嵌入）**弥合口语化短问句与规范化文档陈述句的语义差异，提升操作步骤、原理排查等开放性问题的长尾召回率。入口设快车道闸门：快车道模式或问题为空时零推理、零检索直接结清进度返回空列表。

在标准、深度图谱及重检模式下，先由大模型生成不超过 300 字的专业假设性回答，再将“改写问题 + 假设答案”拼接编码（兼顾原意与文档词汇，防止纯幻觉偏航），经 BGE-M3 生成双路向量，按与普通向量通道完全一致的 ACL 前置过滤与 0.5/0.5 混合检索召回 Top-20，增量返回交由 RRF 融合；任意环节异常均降级为空。

- **输入字段**：`session_id`、`is_stream`、`route_mode`、`item_names`、`rewritten_query`、`tenant_id`、`user_roles`
- **输出写回**：`hyde_embedding_chunks`
- **外部依赖**：对话 LLM（`hyde_prompt`）、BGE-M3 Embedding、`build_milvus_filter(only_active=True)`、Milvus `chunks_collection` 混合检索、任务状态追踪
- **内部执行步骤**：
  1. 登记运行状态；检查 `route_mode == 'fast'`，命中则直接短路返回 `{'hyde_embedding_chunks': []}`。
  2. `step_1` 读取 `item_names` 与 `rewritten_query`，问题为空直接返回空召回。
  3. `step_2` 加载 `hyde_prompt` 调用 LLM 生成假设性回答 `hyde_answer`。
  4. `step_3` 拼接 `问题：{rewritten_query}，假设性答案：{hyde_answer}` 执行 `generate_embeddings`，构建强制 ACL 过滤表达式并在 `chunks_collection` 执行 `hybrid_search`。
  5. `step_4` 扁平化结果并注入 `score = distance`、`type = 'milvus'`，登记完成返回增量字典。
- **关键参数与阈值**：
  - `ranker_weights = (0.5, 0.5)`、`norm_score = True`、`limit = 20`
  - `output_fields` 与 `node_search_embedding` 保持一致
- **异常与降级策略**：
  - `fast` 模式零 LLM 零检索短路；LLM 或 Milvus 异常全部捕获降级为空列表 `[]`。

---

### 4.6 `node_web_search_mcp` — 百炼 MCP 联网搜索节点

源码文件：`processor/query_processor/nodes/node_web_search_mcp.py`

![[查询/05_百炼MCP联网搜索.md]]

#### 实现逻辑说明

本节点作为外部知识补充通道，通过百炼 MCP 流式 HTTP 服务联网检索，在本地知识库覆盖不足时补充外部资料。快车道模式或改写问题为空时直接跳过网络调用返回空列表，避免公网耗时拖累单点参数直查。

需要联网时，节点通过独立事件循环桥接异步 MCP 客户端（开启工具缓存、60 秒超时、最多重试 3 次），依次完成建连、工具发现并拉取 Top-5 网页结果，且收尾强制释放连接；随后解析 JSON 提取网页列表增量返回，直接汇入下游精排节点（不参与 RRF）。全路径任何网络或解析异常均兜底降级为空。

- **输入字段**：`session_id`、`is_stream`、`route_mode`、`rewritten_query`
- **输出写回**：`web_search_docs`
- **外部依赖**：百炼 MCP Streamable HTTP 服务端（`agents.mcp.MCPServerStreamableHttp`，工具 `bailian_web_search`，Bearer `mcp_config.api_key`）、任务状态追踪
- **内部执行步骤**：
  1. 登记运行状态；检查 `route_mode == 'fast'`，命中则直接跳过联网返回 `{'web_search_docs': []}`。
  2. `step_1` 读取 `rewritten_query`，为空则降级返回 `[]`。
  3. 通过 `asyncio.run(step_2_call_mcp_tool(rewritten_query))` 实例化 `MCPServerStreamableHttp`，执行 `connect() -> list_tools() -> call_tool('bailian_web_search', {'query': rewritten_query, 'count': 5})`，并在 `finally` 中 `cleanup()`。
  4. `step_3` 解析 `result.content[0].text` 的 JSON 并提取 `pages` 列表。
  5. 登记完成返回 `{'web_search_docs': web_search_docs}`。
- **关键参数与阈值**：
  - `count = 5`、`timeout = 60` 秒、`max_retry_attempts = 3`、`cache_tools_list = True`
- **异常与降级策略**：
  - 连接、列举工具、调用、`asyncio.run`、资源清理或 JSON 解析任一环节异常均捕获降级为 `[]`，且 `finally` 保证尝试 `cleanup()`。

---

### 4.7 `node_query_kg` — 在线知识图谱混合检索节点

源码文件：`processor/query_processor/nodes/node_query_kg.py`

![[查询/06_知识图谱混合检索.md]]

#### 实现逻辑说明

本节点承担面向多商品对比、故障排查与配件依赖的**结构化知识图谱召回**，并在最前端设置**零开销路由闸门**：仅深度图谱模式放行，其余模式（含重检降回的标准模式）不登记任务、不编码、不连 Milvus，直接返回空列表。

放行后将问题经 BGE-M3 编为双路向量，构造强制 ACL 前置过滤并核验图谱集合存在性及 5 项核心查询字段（缺字段直接跳过），随后以 0.5/0.5 权重混合检索 Top-8 三元组。结果统一打上图谱来源标记，缺正文时即时拼装“主体 + 关系 + 客体”并补全标题与正文增量返回；任意异常均降级为空列表。

- **输入字段**：`route_mode`、`session_id`、`is_stream`、`rewritten_query`、`original_query`、`item_names`、`tenant_id`、`user_roles`
- **输出写回**：`kg_docs`
- **外部依赖**：BGE-M3 Embedding、`build_milvus_filter(only_active=True)`、Milvus `entity_name_collection`（含 `has_collection` 与 `describe_collection` Schema 校验）、任务状态追踪
- **内部执行步骤**：
  1. `step_1_check_route_mode`：**零开销路由闸门**——当 `route_mode != 'deep_kg'`（含 `fast` / `standard` / `cache_hit`）时，不生成向量、不连 Milvus、不登记 task，直接返回 `{'kg_docs': []}`。
  2. 登记运行状态；`step_2` 取 `rewritten_query`（回退 `original_query`）生成稠密+稀疏向量。
  3. `step_3` 兼容字符串/列表形式 `item_names`，调用 `build_milvus_filter(only_active=True)` 构建强制 ACL 过滤表达式。
  4. `step_4` 校验集合配置、客户端、存在性及 `KG_REQUIRED_FIELDS` 后执行 `hybrid_search(limit=8)`。
  5. `step_5` 转为统一文档结构：标记 `type='kg'`、`score=distance`，缺失 `content` 时拼装 `【主体】【关系】【客体】`，补全 `text` 与 `title`，截断至前 8 条。
  6. `finally` 登记完成并返回 `{'kg_docs': kg_docs}`。
- **关键参数与阈值**：
  - `KG_SEARCH_LIMIT = 8`、`KG_DENSE_WEIGHT = 0.5`、`KG_SPARSE_WEIGHT = 0.5`、`norm_score = True`
  - `KG_OUTPUT_FIELDS = ['head', 'relation', 'tail', 'evidence', 'content', 'item_name', 'file_title', 'doc_version']`
  - `KG_REQUIRED_FIELDS = {'tenant_id', 'access_roles', 'is_active', 'dense_vector', 'sparse_vector'}`
- **异常与降级策略**：
  - 问题为空、向量失败、集合未配置/不存在/缺字段或检索格式化异常均安全捕获降级为 `[]`。

---

### 4.8 `node_rrf` — 倒数排名融合排序节点（RRF）

源码文件：`processor/query_processor/nodes/node_rrf.py`

![[查询/07_RRF倒数排名融合.md]]

#### 实现逻辑说明

本节点是一级汇聚节点，通过 LangGraph 多起点边等待本地普通向量与 HyDE 两路检索全部完成后触发一次，对同构本地切片执行去重合并与**加权倒数排名融合（RRF）**；联网与图谱结果来源异构且缺切片编号，留待下游精排统一合并。

融合不依赖原始距离尺度，仅按通道内名次计算平滑得分（两路权重各 0.5，常数取 60 抑制头部抖动）：双路共命中切片得分叠加跃升，单路为空时自动跳过空通道，两路全空返空列表。同时过滤脏数据并为缺失切片编号的记录生成匿名占位键防覆盖，最终降序截取 Top-15 交付精排。

- **输入字段**：`session_id`、`is_stream`、`embedding_chunks`、`hyde_embedding_chunks`
- **输出写回**：`rrf_chunks`
- **外部依赖**：任务状态追踪
- **内部执行步骤**：
  1. 登记运行状态；`step_1` 读取 `embedding_chunks` 与 `hyde_embedding_chunks`（仅融合本地向量与 HyDE，不融合 Web/KG）。
  2. 封装加权通道列表 `[(0.5, embedding_chunks), (0.5, hyde_embedding_chunks)]`。
  3. `step_2_use_rrf_rank(data_list, k=60, top_k=15)`：遍历非空通道，按 `chunk_id` 去重并累加：
     $$\text{score}(d) = \sum_{i} w_i \cdot \frac{1}{k + \text{rank}_i(d)}$$
     回写 `score`，按 `score` 降序排序并截取 Top-15。
  4. 写回 `state['rrf_chunks']`，登记完成并返回完整 `state`。
- **关键参数与阈值**：
  - `RRF_K = 60`、`RRF_TOP_K = 15`，两路权重均为 `0.5`
- **异常与降级策略**：
  - 单路为空（如 `fast` 模式下 HyDE 为空）跳过空通道；两路全空返回 `[]` 交由下游优雅降级。
  - 跳过非 dict 脏数据；`chunk_id` 缺失时使用 `f'__anon__{id(chunk)}'` 兜底，防止多个 `None` 键互相覆盖。

---

### 4.9 `node_rerank` — 跨编码器精排与 Small-to-Big 父块回捞节点

源码文件：`processor/query_processor/nodes/node_rerank.py`

![[查询/08_跨编码器精排与父块回捞.md]]

#### 实现逻辑说明

本节点是二级总汇聚节点，等待 RRF、联网搜索与知识图谱三路就绪后，依次完成异构对齐、跨编码器精排、动态断崖截断与 **Small-to-Big 父块回捞**。三路先映射为统一结构（全空直接返空）；构造问答对时针对 512 token 窗口采用确定性、零大模型调用的字符硬截断（保底保留 50 字符，分词器不可用时按每字符约 1.3 token 估算）并回写正文。

精排优先走安全打分封装，失败回退本地模型，全失败则置 0 分保留融合原序。降序排列后在 1–10 条窗口内做**相邻分数断崖检测**（绝对分差超过 0.5 或相对降幅超过 25% 即截断去噪，分母设极小值防除零）；最后按去重父块编号从 MongoDB 批量回捞完整父章节或整表替换正文，并对同父块多条子块去重仅留最高分首条（库不可用或无父块编号时静默保留原文）。

- **输入字段**：`session_id`、`is_stream`、`rrf_chunks`、`web_search_docs`、`kg_docs`、`rewritten_query`
- **输出写回**：`reranked_docs`
- **外部依赖**：Reranker 精排模型与 Tokenizer（`compute_token_number`、`score_pairs_safely`、`get_reranker_model().compute_score`）、MongoDB 父块存储（`fetch_parent_docs_by_ids`）、任务状态追踪
- **内部执行步骤**：
  1. 登记运行状态；`step_1` 读取三路召回结果与 `rewritten_query`。
  2. `step_2_merge_rrf_and_web`：将 `rrf_chunks`、`web_search_docs`、`kg_docs` 对齐为统一字典结构（`title`/`text`/`score`/`type`/`url`/`chunk_id`/`parent_id`/`item_name`/`file_title`）；三路全空直接返回 `{'reranked_docs': []}`。
  3. `step_3_create_question_answer_pair`：计算问题 token 数与答案预算（`512 - 4 - question_token_len`），超长文档按字符确定性硬截断（零 LLM 调用，保留至少 50 字符）并回写 `chunk['text']`，构造 `[[query, answer], ...]` 对。
  4. `step_4_list_score_and_rank`：通过 `_score_pairs_safely` 批量打分，归一化为 `list[float]` 写入 `score` 并按 `score` 降序排序。
  5. `step_5_dynamic_topk`：在 `[RERANK_MIN_TOPK, min(RERANK_MAX_TOPK, len)]` 窗口内执行相邻分数断崖检测——若绝对差 `diff > 0.5` 或相对降幅 `ratio > 0.25`（分母取 `max(abs(current_score), 1e-6)`）即截断。
  6. `step_6_expand_parent_docs`：收集去重后的 `parent_id`，批量调用 `fetch_parent_docs_by_ids` 从 MongoDB 回捞完整父章节/完整表格，用父块正文替换子块 `text`（原内容保留于 `child_text`，标记 `is_parent_expanded=True`），并按 `parent_id` 去重（仅保留最高分首条）。
  7. 写回 `state['reranked_docs']`，登记完成并返回完整 `state`。
- **关键参数与阈值**：
  - `RERANK_MAX_TOPK = 10`、`RERANK_MIN_TOPK = 1`
  - `RERANK_GAP_RATIO = 0.25`、`RERANK_GAP_ABS = 0.5`、`RERANK_SCORE_EPSILON = 1e-6`
  - `RERANK_MAX_INPUT_TOKENS = 512`、预留特殊标记 `4`、`RERANK_SUMMARY_CHAR_RATIO = 1.3`、`RERANK_MIN_SUMMARY_CHARS = 50`
- **异常与降级策略**：
  - Tokenizer 不可用时按 `len(content) * 1.3` 降级估算 token 数。
  - 精排优先 `score_pairs_safely`，失败回退 `get_reranker_model().compute_score(..., normalize=True)`；全失败则全置 `score=0.0` 保留 RRF 原顺序，断崖检测自动退化为不截断。
  - MongoDB 不可用、无 `parent_id` 或父块缺失时静默保留子块原文不中断主链路。

---

### 4.10 `node_query_expand_retry` — Agentic 反思重检与查询扩展节点

源码文件：`processor/query_processor/nodes/node_query_expand_retry.py`

![[查询/09_反思重检与查询扩展.md]]

#### 实现逻辑说明

本节点提供可控的**自我反思重检**机制：当首轮精排最高分低于 0.40（含空召回）且重检次数小于 1 时触发，经二次校验后以确定性、零大模型调用的方式按“改写问题 -> 商品名 -> 原始问题”去重拼接扩展问句（限 200 字），把实体词并入文本以防后续放宽过滤后语义漂移。

增量更新严格守住三条底线：一是**硬熔断与通道升级**（重检计数加 1、路由统一设为标准模式以激活 HyDE 与联网，第二轮后必然熔断）；二是**清空 7 个首轮脏检索状态**（含本地/HyDE/RRF/精排/联网/图谱结果及首轮问题向量，防止残留混入或误写语义缓存）；三是**零信任权限底线**（仅放宽商品过滤，严守租户与角色 ACL；即便节点异常也会强制计数加 1 并清脏状态，杜绝死循环与越权）。

- **输入字段**：`session_id`、`is_stream`、`answer`、`route_mode`、`retry_count`、`reranked_docs`、`rewritten_query`、`original_query`、`item_names`、`tenant_id`、`user_roles`
- **输出写回**：`rewritten_query`、`retry_count`、`item_names`、`route_mode`、`embedding_chunks`、`hyde_embedding_chunks`、`rrf_chunks`、`reranked_docs`、`web_search_docs`、`kg_docs`、`query_dense_vector`、`tenant_id`、`user_roles`
- **外部依赖**：任务状态追踪（零 LLM、零外部存储调用）
- **内部执行步骤**：
  1. 登记运行状态。
  2. `step_1_check_need_retry`：调用 `should_retry(state)` 与 `top_rerank_score(reranked_docs)` 做二次防御校验，不满足重检条件直接返回 `{}`。
  3. `step_2_build_expanded_query`：确定性零外部调用扩展问题——按 `rewritten_query -> item_names -> original_query` 顺序去重拼接并截断至 200 字符。
  4. `step_3_reset_retrieval_state`：构造增量字典：
     - `rewritten_query = expanded_query`、`retry_count += 1`、`item_names = []`（放宽商品过滤，实体词已并入查询文本）、`route_mode = 'standard'`；
     - 显式清空 7 个脏状态字段：`embedding_chunks`、`hyde_embedding_chunks`、`rrf_chunks`、`reranked_docs`、`web_search_docs`、`kg_docs`、`query_dense_vector`（防旧向量误写语义缓存）；
     - 归一化并强制保留 `tenant_id`（空回落 `'default'`）与 `user_roles`（强制含 `'public'`）。
  5. `finally` 登记完成并返回增量字典。
- **关键参数与阈值**：
  - `RETRY_SCORE_THRESHOLD = 0.40`、`MAX_RETRY_COUNT = 1`、`QUERY_EXPAND_MAX_CHARS = 200`
  - `DEFAULT_TENANT = 'default'`、`PUBLIC_ROLE = 'public'`
- **异常与安全策略**：
  - **Zero-Trust 安全底线**：重检仅放宽 `item_names`，严禁放宽 `tenant_id` 与 `user_roles` ACL。
  - **异常硬熔断**：节点内发生任何异常均强制 `retry_count += 1`、升级 `route_mode='standard'`、保留租户与角色并清理 7 个检索脏状态，杜绝无限循环。

---

### 4.11 `node_answer_output` — 答案生成、角标溯源与缓存回写节点

源码文件：`processor/query_processor/nodes/node_answer_output.py`

![[查询/10_答案生成与角标溯源.md]]

#### 实现逻辑说明

本节点是查询图终结汇合点，承接正常生成、无召回拒答及上游反问/缓存命中短路四类终态。若上游已填答案则跳过生成直达收尾；若无有效召回或问题为空，直接输出统一友好拒答话术（流式模式同步推送 SSE 增量防空流）而不调大模型。

有召回时，读取有效历史（助手截断 50 字），仅为非空文档按序分配连续 `[1][2]...` 角标并标注来源（联网、图谱三元组、表格或切片），连同 200 字摘录引用列表与索引区块组装提示词；推理时按需挂载 Langfuse 追踪（异常降级无回调），支持 SSE 逐块流式推送，并从文档链接及正文 Markdown 语法中去重提取图片地址。末尾“尽力而为”完成三项收尾（失败均不阻断返回）：落库助手回复、在“非缓存命中 + 有召回 + 有答案 + 前置向量非空”时复用向量回写语义缓存、消费起始时间戳上报端到端指标日志，并在退出时强制结清完成状态。

- **输入字段**：`session_id`、`is_stream`、`answer`、`reranked_docs`、`item_names`、`rewritten_query`、`original_query`、`route_mode`、`tenant_id`、`user_roles`、`query_dense_vector`、`retry_count`、`citations`、`image_urls`
- **输出写回**：`answer`、`image_urls`、`citations`
- **外部依赖**：MongoDB 历史读写、对话 LLM（`answer_out` 模板，支持 `stream` / `invoke`）、SSE 推送（`push_to_session`, `SSEEvent.DELTA`）、Langfuse 回调（`get_langfuse_callback`）、语义缓存（`semantic_cache.store`）、观测指标（`consume_query_start`, `record_rag_metrics`）、任务状态追踪
- **内部执行步骤**：
  1. 记录 `node_start_ts`，登记运行状态。
  2. `step_1_has_answer`：若上游（反问/拒答/语义缓存命中）已填充 `answer`，直接跳过生成分支进入步骤 9–11。
  3. `step_2_validate_and_get_data`：若 `reranked_docs` 或 `rewritten_query` 为空，走 `step_2b_build_refusal_answer` 输出统一拒答话术 `REFUSAL_ANSWER`（流式模式下同步推送 `SSEEvent.DELTA` 避免空流），置空 `image_urls` 与 `citations`，不调用 LLM。
  4. `step_3` 读取 MongoDB 有效历史对话（`item_names` 非空）。
  5. `step_4_build_context_and_citations`：仅为正文非空文档分配连续角标 `[1][2]...`，判定来源类型（`联网搜索` / `知识图谱(三元组)` / `知识库(表格)` / `知识库(切片)`），生成 Prompt `context` 与结构化 `citations` 列表（摘要截断 200 字符）。
  6. `step_4b_create_answer_prompt`：拼接历史（assistant 截取前 50 字符）、来源索引与正文，加载 `answer_out` 模板生成最终 Prompt。
  7. `step_5_call_llm_create_answer`：通过 `_build_llm_client_with_tracing` 获取带可选 Langfuse 回调的 LLM；流式调用 `stream()` 并逐块推送 `SSEEvent.DELTA`，非流式调用 `invoke()`。
  8. `step_6_extract_chunk_and_url_image`：提取文档图片后缀 URL（`.png/.jpg/.gif/.jpeg/.svg`）及正文 Markdown 图片链接 `![...](...)` 并保序去重；写回 `answer` / `image_urls` / `citations`。
  9. `step_7` 保存 assistant 回复至 MongoDB。
  10. `step_8_store_semantic_cache`：同时满足 `route_mode != 'cache_hit'`、有召回、有答案且 `query_dense_vector` 非空时，复用前置向量回写 `semantic_cache.store()`。
  11. `step_9_record_rag_metrics`：调用 `consume_query_start` 计算端到端延迟（缺失时回退 `node_start_ts`），调用 `record_rag_metrics` 输出结构化指标；`finally` 强制调用 `add_done_task` 并返回完整 `state`。
- **关键参数与阈值**：
  - `CITATION_SNIPPET_CHARS = 200`；历史 assistant 截断 50 字符
  - 支持图片 URL 后缀：`.png`、`.jpg`、`.gif`、`.jpeg`、`.svg` 及正则 `r'\!\[.*?\]\((.*?)\)'`
- **异常与降级策略**：
  - MongoDB 历史读写失败降级忽略；Langfuse 回调初始化失败自动降级为无回调 `get_llm_client()`。
  - 无召回拒答、缓存命中或反思重检清空 `query_dense_vector` 后均跳过缓存回写；缓存写入与指标打点异常仅记日志忽略。

---

## 5. 关键配置项（`.env` 参数说明）与评测/排障指南

### 5.1 完整 `.env` 环境变量清单

| 环境变量名 | 默认值 / `.env.example` 参考 | 来源模块 | 用途说明 |
| :--- | :--- | :--- | :--- |
| `PROJECT_ROOT` | 自动向上递归查找 `.env` 所在目录 | `utils/path_util.py` | 显式指定项目根目录（生产容器无 `.env` 时必配） |
| `MINERU_API_TOKEN` | `None` (`.env.example: xxx`) | `common/config/mineru_config.py` | MinerU 文档解析服务 API Token |
| `MINERU_BASE_URL` | `None` (`https://mineru.net/api/v4`) | `common/config/mineru_config.py` | MinerU API 基础地址 |
| `LLM_DEFAULT_MODEL` | `None` (`qwen-flash`；`lm_utils` 兜底 `qwen3-32b`) | `common/config/lm_config.py`, `utils/lm/lm_utils.py` | 默认文本大语言模型名称 |
| `VL_MODEL` | `None` (`qwen3-vl-flash`) | `common/config/lm_config.py` | 默认多模态视觉理解模型名称 |
| `OPENAI_API_KEY` | `None` (`.env.example: xxx`) | `common/config/lm_config.py`, `common/config/bailian_mcp_config.py` | OpenAI 兼容接口 API Key（同时被百炼 MCP 复用） |
| `OPENAI_BASE_URL` | `None` (`https://dashscope.aliyuncs.com/compatible-mode/v1`) | `common/config/lm_config.py` | OpenAI 兼容接口基础地址 |
| `LLM_DEFAULT_TEMPERATURE` | `0.1` | `common/config/lm_config.py` | LLM 默认采样温度 |
| `MINIO_ENDPOINT` | `None` (`192.168.10.150:9000`) | `common/config/minio_config.py` | MinIO 服务端地址（`host:port`） |
| `MINIO_ACCESS_KEY` | `None` (`minioadmin`) | `common/config/minio_config.py` | MinIO Access Key |
| `MINIO_SECRET_KEY` | `None` (`minioadmin`) | `common/config/minio_config.py` | MinIO Secret Key |
| `MINIO_BUCKET_NAME` | `None` (`knowledge-base-files`) | `common/config/minio_config.py` | MinIO 知识库文件默认存储桶名 |
| `MINIO_IMG_DIR` | `None` (`/upload-images`) | `common/config/minio_config.py` | MinIO 图片存储目录前缀 |
| `MINIO_SECURE` | `False`（严格比对 `== 'True'`） | `common/config/minio_config.py` | MinIO 是否启用 HTTPS/TLS |
| `EMBEDDING_MODE` | `local`（合法值 `local` / `remote`） | `common/config/embedding_config.py` | Embedding 推理模式 |
| `EMBEDDING_REMOTE_URL` | `''` | `common/config/embedding_config.py` | Embedding 远程推理服务 URL（TEI/Xinference/自建聚合） |
| `EMBEDDING_REMOTE_API_KEY` | `''` | `common/config/embedding_config.py` | Embedding 远程服务 Bearer 鉴权 Key |
| `EMBEDDING_REMOTE_CONNECT_TIMEOUT` / `EMBEDDING_REMOTE_READ_TIMEOUT` / `EMBEDDING_REMOTE_BATCH_SIZE` | `3` / `30` / `16` | `utils/lm/embedding_utils.py` | Embedding 远程连接超时(s)、读取超时(s)、单批条数 |
| `BGE_M3_PATH` | `None`（兜底 `BAAI/bge-m3`） | `common/config/embedding_config.py`, `utils/lm/embedding_utils.py` | 本地 BGE-M3 模型缓存/目录路径 |
| `BGE_M3` | `None` (`BAAI/bge-m3`) | `common/config/embedding_config.py` | BGE-M3 官方模型标识 |
| `BGE_DEVICE` | `None`（兜底 `cpu`） | `common/config/embedding_config.py`, `utils/lm/embedding_utils.py` | BGE-M3 运行设备（`cpu` / `cuda:0` 等） |
| `BGE_FP16` | `False`（`1`/`True`/`true` 为 True） | `common/config/embedding_config.py` | BGE-M3 是否启用 FP16 半精度推理 |
| `RERANKER_MODE` | `local`（合法值 `local` / `remote`） | `common/config/reranker_config.py` | Reranker 推理模式 |
| `RERANKER_REMOTE_URL` | `''` | `common/config/reranker_config.py` | Reranker 远程精排服务 URL |
| `RERANKER_REMOTE_API_KEY` | `''` | `common/config/reranker_config.py` | Reranker 远程服务 Bearer 鉴权 Key |
| `RERANKER_REMOTE_CONNECT_TIMEOUT` / `RERANKER_REMOTE_READ_TIMEOUT` / `RERANKER_REMOTE_BATCH_SIZE` | `3` / `30` / `32` | `utils/lm/reranker_utils.py` | Reranker 远程连接超时(s)、读取超时(s)、单批条数 |
| `BGE_RERANKER_LARGE` | `BAAI/bge-reranker-v2-m3` | `common/config/reranker_config.py` | 本地 Reranker 模型路径或仓库标识 |
| `BGE_RERANKER_DEVICE` | `cpu` | `common/config/reranker_config.py` | Reranker 运行设备 |
| `BGE_RERANKER_FP16` | `False`（`1`/`True`/`true` 为 True） | `common/config/reranker_config.py` | Reranker 是否启用 FP16 半精度推理 |
| `MILVUS_URL` | `None` (`http://192.168.10.150:19530`) | `common/config/milvus_config.py` | Milvus 连接 URI |
| `CHUNKS_COLLECTION` | `None` (`kb_chunks`) | `common/config/milvus_config.py` | Milvus 切片集合名 |
| `ITEM_NAME_COLLECTION` | `None` (`kb_item_names`) | `common/config/milvus_config.py` | Milvus 商品/实体名称集合名 |
| `ENTITY_NAME_COLLECTION` | `None` (`kb_graph_entity_names`) | `common/config/milvus_config.py` | Milvus 知识图谱三元组集合名 |
| `MONGO_URL` | `None` (`mongodb://192.168.10.150:27017`) | `mongo_history_utils.py`, `mongo_parent_store.py` | MongoDB 连接地址 |
| `MONGO_DB_NAME` | `None` (`kb002`) | `mongo_history_utils.py`, `mongo_parent_store.py` | MongoDB 数据库名 |
| `REDIS_URL` | `''`（未配置降级进程内 LRU） | `utils/cache/semantic_cache.py` | 语义缓存 Redis 连接地址 |
| `MCP_DASHSCOPE_BASE_URL` | `None` (`https://dashscope.aliyuncs.com/api/v1/mcps/WebSearch/mcp`) | `common/config/bailian_mcp_config.py` | 阿里云百炼 WebSearch MCP 服务地址 |
| `LANGFUSE_PUBLIC_KEY` / `LANGFUSE_SECRET_KEY` / `LANGFUSE_HOST` / `LANGFUSE_BASE_URL` | `''`（未配置禁用 Langfuse） | `utils/observability/tracing.py` | Langfuse 链路追踪凭据与地址（`LANGFUSE_HOST` 优先于 `LANGFUSE_BASE_URL`） |
| `LOG_CONSOLE_ENABLE` / `LOG_CONSOLE_LEVEL` / `LOG_FILE_ENABLE` / `LOG_FILE_LEVEL` / `LOG_FILE_RETENTION` | `True` / `INFO` / `True` / `INFO` / `7 days` | `common/logging/logger.py` | Loguru 控制台与文件日志开关、级别与保留周期 |

### 5.2 Prompt 模板清单与可观测性埋点

#### Prompt 模板清单（`common/prompt/`）

| 模板文件 | 占位符 | 用途 |
| :--- | :--- | :--- |
| `common/prompt/answer_out.prompt` | `context`, `citation_list`, `history`, `item_names`, `question` | 最终问答生成：强制基于参考内容作答、句末 `[序号]` 角标（每句最多 3 个升序）、表格忠实复述、无依据统一拒答、【图片】区块输出及自检 |
| `common/prompt/hyde_prompt.prompt` | `rewritten_query` | HyDE 假设性文档生成：输出不超过 300 字的专业中文假设性回答用于向量召回增强 |
| `common/prompt/image_summary.prompt` | `root_folder`, `image_content[0]`, `image_content[1]` | 多模态图片摘要：结合文档名与前后上下文生成 50 字以内中文图片摘要 |
| `common/prompt/item_name_recognition.prompt` | `file_title`, `context` | 入库主体识别：提取带品牌、型号和名称的完整商品名称字符串 |
| `common/prompt/kg_triple_extract.prompt` | `item_name`, `file_title`, `chunk_text` | 离线图谱三元组抽取：严格限定 4 类标准关系，输出 JSON 三元组（`head`/`relation`/`tail`/`evidence`） |
| `common/prompt/product_recognition_system.prompt` | 无 | 商品识别专家 System Prompt（备用模板，当前主链路未调用） |
| `common/prompt/rerank_text_refine.prompt` | `question`, `answer`, `limit` | 重排前长文本精简提炼模板（历史/备用模板，当前 `node_rerank` 主链路已改为确定性截断，未调用此模板） |
| `common/prompt/rewritten_query_and_itemnames.prompt` | `query`, `history_text` | 查询阶段多轮指代消解与问题改写：提取 `item_names` 并输出不超过 100 字符的独立完整 `rewritten_query`（JSON） |

#### 可观测性埋点说明

- **统一日志与耗时装饰器（`common/logging/logger.py`）**：基于 `loguru`，文件落盘 `{PROJECT_ROOT}/logs/app_{time:YYYYMMDD}.log`（每日 00:00 轮转、默认保留 7 天、UTF-8、`enqueue=True` 异步线程安全、`backtrace=True`、`diagnose=True`），通过 `fix_log_position` patch 穿透封装帧精确定位业务代码行号。提供 `@node_log(node_name)`（自动提取 `session_id`/`task_id`）与 `@step_log(step_name)` 记录节点/步骤耗时（ms）与异常堆栈。
- **Langfuse 链路追踪（`utils/observability/tracing.py`）**：`get_langfuse_callback(session_id, tenant_id, user_roles)` 零 import 期网络 I/O；未配密钥或缺包静默返回 `None`；同时兼容 Langfuse v3（`langfuse.langchain.CallbackHandler`）与 v2（`langfuse.callback.CallbackHandler`），构造采用三级参数回退，异常绝不中断主链路。
- **端到端延迟与结构化指标**：`mark_query_start` / `consume_query_start` 通过线程安全 `OrderedDict`（上限 2000 条、TTL 3600s、一次性消费）统计查询总延迟而不污染 `QueryGraphState`；`record_rag_metrics` 输出单行 JSON 日志 `[RAG_METRICS] {...}`，包含 `event`、`session_id`、`route_mode`、`latency_ms`、`top_score`、`retry_count`、`cache_hit`、`ts`。

### 5.3 评测入口与常见排障指南

#### 企业级评测入口（`eval/run_enterprise_eval.py`）

- **黄金评测集**：`eval/golden_dataset.json`（10 条样本，覆盖 `fast_param`、`table_lookup`、`multi_product_deep_kg`、`cross_tenant_acl`、`low_score_retry_refusal` 五类场景，含 `dept_a` 与 `dept_b` 双租户）。
- **离线安全回归门禁（`--mode smoke`）**：零外部依赖，通过 `sys.modules` 最小桩屏蔽缺失第三方库，执行 9 组核心断言：黄金集契约、ACL 过滤与防注入、语义缓存隔离与热切失效、3000 字长表格防腰斩、路由分类、空召回与重检熔断、反思重检保留租户/ACL、空问题降级、主图静态连线校验。
- **在线全链路评测（`--mode ragas`）**：调用真实 `query_app.invoke` 执行黄金集并输出 `eval/enterprise_eval_report.json`；优先计算 Ragas 四维指标（`faithfulness` / `answer_relevancy` / `context_precision` / `context_recall`），Ragas 不可用时降级 `lexical_proxy` 近似指标并将状态标为 `FAILED`。门禁要求：样本异常 `= 0`、ACL 泄漏 `= 0`、禁止词违规 `= 0`、路由准确率 `>= 0.80`、拒答准确率 `>= 0.80`。

#### 常见排障指南

| 现象 / 报错 | 根因分析与处理方案 |
| :--- | :--- |
| **Milvus 存量集合 Schema 不兼容被拦截或跳过** | 旧集合缺少 `parent_id`/`tenant_id`/`access_roles`/`doc_version`/`is_active` 等治理字段时，`node_import_milvus` / `node_item_name_recognition` 会抛 `RuntimeError` 拦截；`node_import_kg` 缺少 `KG_REQUIRED_FIELDS` 时安全跳过。请在 `.env` 切换至新集合名（`CHUNKS_COLLECTION=kb_chunks_v2`、`ITEM_NAME_COLLECTION=kb_item_names_v2`、`ENTITY_NAME_COLLECTION=kb_graph_entity_names_v2`）并重新导入。 |
| **Embedding / Reranker 远程推理失败或稀疏通道降级** | 远程服务 5xx/超时或未配 URL 时自动降级本地模型；若本地依赖（`pymilvus.model` / `FlagEmbedding`）同时缺失，Embedding 抛 `RuntimeError`，Reranker 降级返回全 `0.0` 分。若远程 Embedding 服务不返回稀疏向量，稀疏通道自动降级为空字典并输出告警。 |
| **LLM 客户端初始化报配置缺失 `ValueError`** | `lm_utils.py` 报错文案提示配置 `OPENAI_API_BASE`，但 `common/config/lm_config.py` 实际读取的环境变量名为 **`OPENAI_BASE_URL`**，排查时请核对 `.env` 中的 `OPENAI_BASE_URL` 与 `OPENAI_API_KEY`。 |
| **MongoDB 父文档或历史会话不可用** | 未配置 `MONGO_URL`/`MONGO_DB_NAME`、缺 `pymongo` 或探活超时（2s）时，`mongo_parent_store` 进入 60s 冷却期并静默降级，Small-to-Big 自动回退子块原文；`mongo_history_utils` 模块加载期失败仅 warning，后续调用懒加载重连失败会抛异常。 |
| **语义缓存降级或文档更新后出现旧答案** | `REDIS_URL` 未配置、缺 `redis` 包或 0.5s 探活失败时，`SemanticCache` 在本进程永久降级为进程内 LRU；若绕过 `node_import_milvus` 更新知识库，需手动调用 `semantic_cache.invalidate_tenant(tenant_id)` 避免脏读。 |
| **项目根目录定位失败 `FileNotFoundError`** | `utils/path_util.py` 启动时向上递归查找 `.env`；生产容器未挂载 `.env` 时必须在环境变量中显式设置 `PROJECT_ROOT`。 |
| **SSE 流式连接立即断开** | 若 `/query` 未在主线程同步调用 `create_sse_queue`，前端连接 `/stream/{session_id}` 会因队列不存在立即退出；当前已通过主线程同步建队 + `create_sse_queue` 幂等复用修复，排查时确认流式请求先经 `/query`（`is_stream=True`）再订阅 `/stream/{session_id}`。 |
