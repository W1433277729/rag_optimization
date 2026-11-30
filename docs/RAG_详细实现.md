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

作为离线导入状态图的唯一入口，本节点承担“格式分流、版本定界、前置去重”三项核心职责，目标是在触发任何高成本外部调用（如 MinerU 云端 PDF 解析、视觉摘要、大模型主体识别与向量化）之前完成快速拦截与元数据初始化。节点首先登记运行中状态并校验本地文件路径是否为空，再依据文件后缀设置分支标记：Markdown 文件开启直读分支，PDF 文件开启解析分支，其余不支持的格式则直接告警返回，由下游入口路由终止流程。

在完成格式判定并提取不含后缀的文档标题后，节点会对租户标识执行空值归一化（为空时统一回落为默认租户），确保后续去重与版本治理均在明确的租户边界内生效。随后，节点按 1MB 分块流式读取**原始上传文件字节**并计算 SHA-256 文档指纹；之所以对原始文件而非解析后的 Markdown 取指纹，是为了避免 MinerU 模型或版本升级带来微小排版差异从而触发“假变更”。与此同时，节点为本次入库生成 12 位十六进制随机版本号，并主动重置跳过标记，防止复用状态残留导致误短路。

最后，节点持“租户 + 文档标题 + 文档指纹”查询 MongoDB 文档版本注册表：若已存在同租户、同文档且指纹完全一致的生效版本，则置为跳过状态，由入口条件边按最高优先级直接短路至流程终点；若读取文件计算指纹或访问 MongoDB 发生任何异常，节点均保守降级为允许正常入库，绝不因去重旁路故障阻断文档导入主流程。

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

本节点负责将非结构化 PDF 文档经由 MinerU 云端视觉语言模型解析服务，转化为保留标题层级、表格结构与图片引用的标准 Markdown 文档。执行前会先校验 PDF 文件是否存在，并在未指定输出目录时自动回落至项目根目录下的默认输出目录并递归创建，确保解析产物拥有确定的落盘位置。

云端解析采用“申请预签名地址 -> 纯净直传文件 -> 异步轮询结果”三段式流程。首先携带鉴权令牌向 MinerU 批量任务接口申请上传地址，显式指定视觉模型版本以获得更高质量的版面还原能力，获取任务批次号与预签名上传链接；随后读取本地 PDF 原始字节，在独立的 HTTP 会话中主动关闭系统环境变量代理（避免代理注入额外请求头导致对象存储预签名校验失败），直接通过上传请求将文件推送至云端；接着进入最长 600 秒、每 3 秒一次的状态轮询，对临时网络波动与服务端 5xx 错误自动休眠重试，而对不可恢复错误、业务错误码或解析失败状态立即抛错中止，直至任务完成并拿到结果压缩包地址。

下载解析压缩包落盘后，节点在解压前会先检查同名目标目录是否已存在——若存在则彻底删除后重建，防止历史残留图片或旧版文档污染本次入库。解压完成后，节点递归扫描目录下所有 Markdown 文件，按“与原 PDF 同名 > 默认全量文件 > 首个匹配文件”的优先级锁定主文档，并将其统一重命名为与原文件同名的 Markdown 文件写回状态，为下游图片处理与文档切分提供一致的输入路径。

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

本节点解决纯文本检索无法理解文档插图、且本地相对路径图片无法在在线问答界面直接展示的两大痛点，实现“图片语义文本化 + 图片资源图床化”。节点启动后以 UTF-8 编码读取 Markdown 全文并写入状态，随后检查同级图片目录是否存在且非空：若文档不含任何本地图片，则立即结清本节点完成状态并提前返回，避免前端导入进度条因短路未结清而长期停留在运行中。

当存在图片资源时，节点依次执行四个处理阶段。第一阶段扫描图片目录，过滤掉不支持的图片后缀，并通过正则定位每张图片在正文中的引用位置；未被引用的孤立图片直接告警跳过，已引用的图片则截取其前后各 100 个字符作为局部上下文。第二阶段逐张读取图片字节并做 Base64 编码，结合文档标题与前后文构造多模态提示词，调用视觉大模型生成精炼的图片语义摘要，并在每次请求后执行接口限流以防触发上游频率限制。

第三阶段负责 MinIO 图床托管：为避免同一文档重复导入时遗留废弃旧图，节点先按文档前缀列出并批量删除该文档历史图片（显式消费删除接口返回的惰性错误结果以真正触发服务端清理），再逐张上传新图片并拼接公开只读访问地址（单张上传失败仅告警跳过，不中断其余图片）。第四阶段将原文中的本地图片标记统一替换为“带语义摘要的图床链接”，替换时通过匿名回调返回目标文本，防止摘要或链接中的斜杠、反斜杠被正则引擎误当作分组引用；最后将替换后的新文档备份落盘并同步更新状态，使下游切分与向量化天然保留图片语义与可展示链接。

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

本节点是决定 RAG 召回粒度与上下文完整性的核心环节，负责将 Markdown 全文构建为“父章节完整存储 + 子切片精细切分 + 表格防腰斩”的父子双层文档结构。节点首先校验并兜底读取正文内容与文档标题，统一跨平台换行符，同时对租户标识、角色白名单（去空去重排序并强制纳入公共角色）与版本号做归一化兜底。

在按标题切分章节阶段，节点逐行扫描全文并维护 H1–H6 多级标题栈（遇到跳级时自动占位补齐，并拼接出完整的层级标题路径）。扫描过程内置三项结构保护机制：一是通过代码块状态位识别围栏代码块，防止代码注释中的井号被误判为章节标题；二是在相邻正文间刻意保留**单个空行**，防止紧邻的两张独立表格被错误粘连成同一张表；三是设置孤儿行缓存，将首个标题前的前言内容并入第一章（若全文没有任何标题，则直接以文档标题作为单章整体保留）。

进入父子切分阶段后，节点按“租户 + 文档名 + 版本号 + 章节序号”的固定规则为每一章生成唯一父块编号，并将完整章节原文组装为父文档块。对章节正文则按表格行与普通正文拆分成有序片段分别处理：对于表格片段实施**防腰斩策略**——总长不超过 2500 字符的整表严禁拆散、单块完整保留；超过 2500 字符的超长表格仅允许在数据行边界切开，且每个子表强制复制原表前 2 行表头（表头行与分隔行），单行本身超长时也会连同表头独立成块、绝不截断行内信息。对于普通正文，则采用递归字符切分器（目标 600 字符、重叠 50 字符，优先在段落与中文标点处断开），随后仅对同章节内相邻的短文本碎片（小于 400 字符且合并后不超过 1000 字符）进行合并，严格禁止表格参与合并。所有子块补齐序号、父块编号及治理元数据后，先落盘备份 JSON 文件（便于单节点调试恢复），再**抢在子向量入库前**将父块批量写入 MongoDB（写入异常仅降级记日志不阻断主链路），确保在线检索一旦命中子切片即可无缝执行 Small-to-Big 回捞完整章节与整表。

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

本节点旨在为每篇入库文档提炼统一的“核心商品/主体名称”：一方面将其回填至所有切片元数据中，为下游上下文增强编码与在线商品级精准过滤提供锚点；另一方面将其同步向量化写入独立的实体集合，支撑在线查询入口完成商品实体确认、多选一反问以及库外拒答。

节点执行时优先从当前状态读取切片列表；若状态为空（如单节点独立调试场景），则自动从同目录的 JSON 备份文件恢复数据。随后，节点截取前 5 个切片拼接“标题 + 内容”摘要并限制总长不超过 2000 字符，结合文档标题交由对话大模型提取标准商品名称；若模型返回为空，则安全回落为文档标题，并将最终确定的主体名称原地回填到全部切片中。

在写入 Milvus 之前，节点对实体集合实施严格的**存量结构兼容性防护**：若集合尚不存在，则自动创建包含父块编号、租户、角色白名单、版本号、激活状态五大治理字段以及 1024 维 HNSW 稠密与倒排稀疏双索引的新集合；若集合已存在，则强制核验这 5 项治理字段是否齐全，一旦缺失立即抛出带 V2 集合迁移指引的异常中止入库，防止写入旧集合后引发静默跨租户串数据或过滤失效。写入阶段严格遵循**无空窗热切换**逻辑：先经 BGE-M3 生成主体名的稠密 + 稀疏双路向量并插入新版本激活记录，随后执行刷盘确认新版本进入可检索状态；只有刷盘确认成功且版本号非空时，才构造防注入转义表达式，按“同租户 + 同文档 + 非当前版本号”清理旧版本实体记录（若刷盘异常则跳过删除，保障任意时刻均无检索空窗）。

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

本节点负责将上游完成切分与主体回填的子块批量转化为 BGE-M3 稠密 + 稀疏双路向量表示，是在线混合检索（语义相似度与关键词精确匹配结合）的离线基座。节点同样支持状态缺失时的本地恢复机制：当切片列表为空时，自动读取同目录的 JSON 备份文件，并兜底补齐主体名、租户、版本号、角色白名单与父块编号等治理字段，避免历史格式备份在下游写库时触发字段缺失错误。

为了解决孤立子切片（特别是被切分后的短段落或表格片段）丢失归属语境、导致不同商品间“同词不同义”或跨章节串味的问题，节点并未直接对原始正文做向量化，而是采用标准化的**上下文前缀增强**策略：在送入向量模型前，按固定顺序为每条切片动态拼装“商品 + 文档 + 章节 + 内容”的结构化增强文本，在不改动原始存储正文的前提下，为每一条向量赋予完整的业务归属坐标。

在推理执行层面，节点按每批 16 条的粒度攒批调用向量服务，兼顾减少接口交互开销与控制单批显存占用。每批次返回后，节点强制执行防御式长度校验——严格确认返回的稠密向量条数与稀疏向量条数均与当前批次切片数完全一致，一旦出现不匹配立即抛错中止，彻底杜绝向量与切片错位静默入库的严重隐患；校验通过后原地回写双路向量并交付下游入库节点。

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

本节点是离线主干链路的持久化与版本切换核心，负责将完成双路向量化的切片安全写入 Milvus 切片集合，并协同 Milvus、MongoDB 与语义缓存完成“无空窗热切换”闭环。节点入口先校验待入库切片非空并统一归一化租户、角色白名单（强制包含公共角色且按数组容量上限截断至最多 16 个）、版本号、文档标题与文档指纹，随后检查目标集合：不存在则按新版企业级结构（含 5 项治理字段与 HNSW/稀疏双索引）自动建表；已存在则强制校验治理字段完整性，不兼容直接拦截报错。

在写入前的数据清洗阶段，节点过滤掉非法记录及缺少稠密或稀疏向量的异常切片，并对每条记录强制以本次归一化结果统一覆写租户、角色白名单、版本号与激活标记（杜绝切片自带脏值引发跨租户写入）；同时按集合字段长度上限对正文、标题、父标题、文档名、商品名与父块编号做防御式截断，避免单条超长字段拖垮整批写入。

版本切换严格遵循**四步无空窗热切换状态机**：第一步先将新版本切片整批写入并刷盘，确认新数据进入可检索状态；第二步仅在刷盘确认成功的前提下，依次执行三项收尾动作——使用防注入转义表达式删除 Milvus 中同租户、同文档的旧版本向量、清理 MongoDB 旧版本父文档块，以及更新文档版本注册表（若刷盘失败，则这三步一律跳过，既保住旧版本继续可检索避免空窗，又确保下次重传同文件不会被误判为“未变化”而跳过）；第三步无论刷盘是否确认，均**无条件**清空该租户全部命名空间的语义缓存（含 Redis 与本地 LRU），彻底消除“知识库已更新但在线仍命中旧答案”的脏读风险。所有清理与缓存失效步骤均独立捕获异常，单步失败仅记日志不阻断主链路。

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

本节点串联在切片入库之后，作为离线链路的**增强型知识图谱构建通道**，专门从文档切片中提炼跨实体、故障因果与配件耗材关系三元组并向量化写入 Milvus 图谱集合，为在线深度图谱模式（多商品对比、故障排查、耗材检索）提供结构化关系召回。由于图谱属于增强能力，节点整体采用顶层强故障隔离设计，任何配置缺失、模型超时、集合结构不兼容或写库异常均仅记日志并原样返回状态，绝不阻塞或污染文档入库主链路。

在数据准备与集合核验阶段，节点优先读取切片列表（为空时回退至已向量化切片）并补齐商品与治理上下文，随后检查知识图谱集合：不存在则自动创建包含主体、关系、客体、依据、文本内容、多租户治理字段及双路向量的集合；已存在则核验 13 项必填字段，缺失时打印迁移指引并安全跳过，不中断主流程。

核心抽取与向量化分为两步：首先初始化强制输出 JSON 的对话大模型，逐切片截断正文至 4000 字符抽取三元组；对模型输出先剥离可能包裹的代码块标记与噪声以提取合法 JSON，再将近义关系名严格归类收敛至“导致故障、排查步骤、适用配件/耗材、参数对比/依赖”4 类标准关系（无法归类则丢弃），最后按“主体 + 关系 + 客体”执行全局去重并限制单切片最多产出 16 条以防输出膨胀。接着，节点按 Milvus 字符串字段的 UTF-8 字节上限安全裁剪各字段，拼装成可读且可检索的“主体/关系/客体/依据/商品/文档”文本，每批 16 条调用 BGE-M3 生成双路向量（整批失败自动回退逐条重试，单条失败跳过）。最终写库同样遵循无空窗热切换：先写入新版本并尽力刷盘，成功后通过统一权限过滤构造器与转义表达式清理同租户、同文档的旧版本三元组。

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

作为在线查询状态图的入口节点，本节点核心目标是解决多轮对话中的“指代消解”与“实体对齐”问题——在进入昂贵的四路检索之前，先结合历史上下文还原用户的完整独立提问，并将口语化的商品称呼精准对齐到知识库中真实存在、且当前用户有权访问的标准主体名，必要时提前触发反问或拒答短路。

节点首先校验会话标识与原始问题非空，随后从 MongoDB 会话历史集合拉取近期对话记录，并仅保留主体名非空的有效历史轮次（自然滤掉历史上未确认实体的反问或拒答轮次，防止污染上下文）。拼接历史文本时，对较长的助手历史回复截取前 50 个字符以控制上下文长度；随后调用开启 JSON 格式约束的对话大模型，一次性输出抽取出的候选主体列表与消除指代后的独立改写问题（若缺字段则分别安全兜底为空列表与原始问题）。

若模型成功抽取出候选主体名，节点立即经 BGE-M3 批量生成稠密 + 稀疏双路向量，并通过前置 ACL 权限过滤表达式在 Milvus 实体集合中逐一执行混合检索。此处特意采用 0.4（稠密）与 0.6（稀疏）的权重配比，放大关键词权重以强化品牌与型号编码的精确匹配，同时确保无权访问的跨租户商品不会在确认阶段泄露。获得候选结果后，节点按双阈值分层裁决：单个主体命中 0.70 及以上取第 1 名作为高置信确认结果（命中后即跳过该主体的中分候选），未达 0.70 但落在 0.60 至 0.70 区间则取前 2 名作为待选列表。最终按“高分确认 > 中分候选 > 全部为空”的优先级更新状态：有确认主体则写入改写问题与主体列表流转至意图路由；仅有模糊候选则写入“多选一”反问文案；两者皆空则写入拒答提示，并在节点末尾统一将本轮用户消息持久化至 MongoDB，再由下游条件边将反问或拒答分支直接短路至答案输出节点。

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

本节点位于实体确认之后、四路并行检索之前，承担“端到端计时起点打点、单次编码多处复用、语义缓存毫秒级短路、意图分层路由”四项职责，在保障召回精度的同时大幅压降高频问答延迟与大模型推理成本。

节点启动时首先在进程内记录本次会话的查询起始时间戳（供末尾答案输出节点消费并计算端到端耗时，避免污染状态字段）。读取待查问题（优先改写问题，为空时回退原始问题）后，若发现上游已填入答案则直接跳过后续处理；否则调用一次 BGE-M3 提取 1024 维问题稠密向量并暂存至状态——该向量既用于当前语义缓存比对，也会被下游答案节点直接复用于缓存回写，避免重复向量化。

随后，节点按“租户 + 角色”物理隔离维度查询语义缓存（Redis 优先、进程内 LRU 兜底，默认余弦阈值 0.96）：一旦命中且缓存答案非空（拒绝将历史空答案或拒答固化为命中），立即置为缓存命中状态并回填答案、引用角标与图片链接，由下游条件边彻底跳过四路检索与大模型生成，直达答案输出节点。若缓存未命中，则执行零大模型开销的规则路由分类，严格遵循**深度图谱 > 快车道 > 标准模式**的优先级：涉及多商品（2 个及以上）或包含对比选型、故障排查、因果配件关键词归入深度图谱模式以开启知识图谱检索；去空白后不超过 24 字、命中单点参数词且不含多步开放性动词归入快车道（下游自动跳过 HyDE、联网与图谱）；其余开放性问题归入标准模式。作为旁路加速节点，内部向量化或缓存异常均自动降级为标准模式继续检索，且仅做增量更新，严禁改写或清空租户与角色信息。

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

本节点是四路并行检索中最核心、最稳定的基础召回通道，在快车道、标准、深度图谱以及反思重检等所有非缓存命中模式下均会执行，负责直接依据改写后的用户问题从本地 Milvus 切片集合召回最相关的知识片段。

节点读取改写问题与主体列表后，若改写问题为空仅记告警并安全返回空列表，不中断整体流程；而主体列表为空属于合法业务场景（例如未锁定单一商品，或反思重检阶段主动放宽商品过滤），节点不会抛错，而是照常执行检索。进入检索核心步骤后，节点调用 BGE-M3 为改写问题同时生成稠密向量（语义表征）与稀疏向量（词项权重表征），再统一构造前置 ACL 权限过滤表达式，强制在向量检索最底层落实租户隔离、仅查生效版本与角色白名单校验，并在主体列表非空时追加商品集合收敛条件。

随后，节点以 0.5 稠密（余弦相似度）与 0.5 稀疏（内积）的均衡权重并开启分值归一化，执行混合检索粗排召回 Top-20 切片，同时拉取切片编号、正文、标题、父标题、父块编号、文档名、商品名与序号等下游重排与父块回捞必需字段。返回结果经扁平化处理剥离嵌套结构，统一补充相关性分值与本地向量来源标记；由于本节点处于 LangGraph 四路并行扇出分支中，最终仅返回单键增量结果，避免与其他并行通道发生状态写冲突，且任何向量化或数据库异常均局部捕获降级为空召回。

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

本节点实现了 **HyDE（假设性文档嵌入）**增强召回逻辑，旨在弥合“口语化短问句”与“规范化知识库陈述句”之间的表达差异，尤其适合操作步骤、原理排查等开放性问题，能够显著提升长尾语义召回率。

为了在响应延迟与召回增益间取得平衡，节点在入口设置了显式路由闸门：一旦识别当前处于快车道模式（短句单点参数直查），便不触发任何大模型推理与 Milvus 检索，直接结清任务进度并返回空召回；若改写问题为空也同样短路降级。在标准、深度图谱及反思重检模式下，节点先调用对话大模型围绕改写问题生成一段专业风格的中文假设性回答（不超过 300 字）。

随后进入核心检索阶段：节点并未丢弃原始问句而单独编码假设回答（防止大模型先验幻觉带偏检索意图），而是将“改写问题 + 假设性答案”拼接为融合查询文本，经 BGE-M3 同步生成稠密与稀疏双路向量。检索环节与本地普通向量通道遵循完全一致的安全与权重契约——强制附加租户、生效版本及 ACL 前置过滤，在切片集合上以 0.5/0.5 均衡权重混合检索 Top-20，并将结果扁平化、补齐分值与来源标记后以增量方式返回，交由下游 RRF 节点与普通向量召回结果融合。作为增强通道，大模型生成或检索任意环节异常均捕获降级为空列表，绝不拖累主链路。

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

本节点作为在线查询链路的外部知识补充通道，通过阿里云百炼 MCP 流式 HTTP 服务调用公网搜索引擎，在本地知识库覆盖不足、需要外部通用资料或最新信息时提供补充候选文档。

节点入口首先执行低延迟路由判定：处于快车道模式时直接跳过外部网络调用并返回空结果，避免单点参数查询受公网往返耗时拖累；改写问题为空时同样直接降级。对于需要联网的查询，由于当前状态图节点为同步函数而底层 MCP 客户端为异步协程接口，节点通过独立事件循环桥接异步执行：按配置的百炼服务地址与鉴权头初始化客户端（开启工具列表缓存、60 秒超时与最多 3 次重试），依次完成建连、工具发现，并调用联网搜索工具拉取 Top-5 网页摘要；无论调用成功与否，均在收尾阶段强制释放客户端连接资源。

取得返回结果后，节点安全读取文本载荷并反序列化 JSON 提取网页列表，以增量形式返回状态图（不进入 RRF 融合，而是直接汇入跨编码器精排节点与本地切片、图谱三元组同台打分）。鉴于公网依赖的不可控性，建连、调用、事件循环调度、资源释放与结果解析全路径均设异常兜底，任何错误仅记日志并优雅降级为空召回。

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

本节点承担面向复杂关系推理场景的**结构化知识图谱召回**职责，专为多商品对比选型、故障原因定位、排查步骤追踪以及配件耗材依赖等难以单靠零散文本切片完整作答的问题补全显式实体关系证据。

在执行效率控制上，节点实现了严格的**零开销路由闸门**：在入口最前端（甚至早于任务进度登记、向量编码与 Milvus 连接）先校验路由模式——仅当处于深度图谱模式时才放行；其余所有模式（快车道、标准、缓存命中以及反思重检降回标准模式的第二轮）均直接返回空列表，不消耗任何模型算力与网络开销。

进入深度图谱分支后，节点读取改写问题（为空时回退原始问题）经 BGE-M3 生成稠密 + 稀疏双路向量，兼容字符串与列表两种形式的主体名单，并统一构造强制包含租户、生效标记与角色白名单的 ACL 前置过滤表达式。查询 Milvus 图谱集合前，节点依次检查集合配置、客户端可用性、集合存在性及 5 项核心查询字段（租户、角色白名单、生效标记、稠密与稀疏向量）是否齐全，避免存量旧集合导致在线报错。校验通过后，按 0.5/0.5 均衡权重并开启分值归一化执行混合检索召回 Top-8 三元组，随后将其标准化为下游精排可直接消费的统一文档结构：打上图谱来源标记与相关性分值，若正文缺失则即时拼装“主体 + 关系 + 客体”文本，同时补全标题与正文后增量返回。全流程任意异常均局部兜底为空列表，确保图谱增强通道永不阻断主问答链路。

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

本节点是四路检索之后的一级汇聚节点，通过 LangGraph 多起点汇聚边等待本地普通向量与 HyDE 假设文档向量两路检索全部完成后才触发执行一次，负责将这两路同构本地切片做去重合并与排名融合。设计上特意**不将联网搜索与知识图谱文档纳入 RRF**，因为这两路来源异构、缺少统一切片编号且会在下游精排阶段统一合并打分，避免外部文档在融合与精排之间重复处理或权重失真。

核心算法采用**加权倒数排名融合（RRF）**，不依赖两路原始向量距离的绝对数值尺度，仅基于各通道内部名次计算平滑贡献分：两路各赋予均等权重 0.5，平滑常数取业界常用的 60（用于抑制头部前几名差距过大的抖动），按切片编号建立分数累加表与文档去重表。凡同时被原始问句与 HyDE 假设答案共同命中的高相关切片，两路倒数排名分会自动叠加跃升至前列；若某通道为空（如快车道跳过 HyDE，或单路异常降级），节点直接跳过空通道平滑退化为单路排序，两路全空则返回空列表交由下游优雅处理。

在边界健壮性方面，节点会跳过非字典脏数据，并在遇到缺失切片编号的异常条目时自动生成匿名对象占位键，防止多条无编号记录在去重表中互相覆盖丢失。最终，节点将融合得分回写至各切片，按降序排列并截取 Top-15 写入状态，为下游跨编码器精排留足重排窗口。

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

本节点是多路召回的二级总汇聚节点（经多起点边等待 RRF 融合、联网搜索与知识图谱三路全部就绪后执行），承担“异构候选统一对齐、跨编码器深度交互精排、动态断崖截断去噪、Small-to-Big 父章节完整回捞”四重精炼职责，直接决定送入大模型的证据质量与上下文完整度。

进入节点后，首先将来自本地 RRF、联网搜索和知识图谱的三路异构文档统一映射为包含标题、正文、分值、来源类型、链接、切片编号、父块编号、商品名与文档名的标准结构（三路全空时直接优雅返回空列表）。随后在构造“问题 + 候选文本”精排对时，针对跨编码器 512 token 输入窗口限制，当前实现彻底移除了早期高延迟、易单点故障的串行大模型摘要压缩，改为**确定性、零外部调用的字符硬截断**：按“512 减 4 个特殊标记再减问题 token 数”计算正文可用预算（分词器不可用时按每字符约 1.3 token 降级估算），换算字符上限并保底保留至少 50 字符，超长截断后同步回写正文以保证打分与后续展示一致。

精排打分阶段优先调用封装的安全打分通道，失败则回退本地精排模型，并将返回结果统一规范为浮点分值列表（全部失败则统一置 0 分保留融合原序），再按分值降序重排。紧接着在 1 至 10 条窗口内执行**相邻分数断崖检测**：逐一比较相邻两项的绝对分差与相对降幅（分母设极小值保护防止除零与负分误判），一旦出现绝对分差超过 0.5 或相对降幅超过 25% 的明显相关性断层即立即截断，精准剔除尾部低相关噪声。

完成断崖截断后，节点执行 **Small-to-Big 父块回捞**：收集剩余高质量子块的去重父块编号，一次性向 MongoDB 批量拉取对应的完整父章节或整张表格；命中后将父块全文替换进正文（同时留存原子块原文并标记已扩展），并对指向同一父块的多条子块按精排顺序去重、仅保留分值最高的首条，防止重复章节撑爆最终大模型上下文窗口；若 MongoDB 不可用或文档无父块编号（如联网与图谱结果），则静默保留原文不中断主链路。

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

本节点为在线检索链路引入可控的**自我反思重检**能力：当首轮多路召回与精排的最高相关性分值低于 0.40（包含完全空召回，此时最高分计为 0）且尚未重检过时，下游条件边会将流程路由至本节点，通过放宽过严的实体过滤、扩展查询表达并升级检索通道发起第二轮补救召回。

节点内部先复用与条件边一致的判定逻辑做二次防御校验（防范并发修改或直接调用），确认无既有答案、非缓存命中、重检次数小于 1 且最高分低于 0.40 后才执行查询扩展。查询扩展刻意采用**确定性、零大模型调用的文本重组策略**，避免在补救环节引入额外推理延迟或单点故障：按“改写问题 -> 商品主体名 -> 原始问题”顺序去重拼接并截断至 200 字符。将原商品主体词并入新问题具有明确用意——因为重检随后会清空结构化的商品过滤条件以放宽召回范围，把实体词留在自然语言问题里既能打破过严的精确过滤限制，又可防止语义完全漂移。

构造状态增量更新时，节点严格落实三项工程底线：第一是**通道升级与硬熔断**，将重检次数加 1、并将路由模式统一设为标准模式（若首轮走快车道跳过了 HyDE 与联网，重检会自动激活这两路增强召回；若首轮走深度图谱，第二轮则不再重复查图谱），保证第二轮精排后必然熔断进入答案输出；第二是**彻底清空 7 个首轮脏检索状态**，显式重置本地向量、HyDE、RRF、精排、联网、图谱召回结果及首轮问题稠密向量（尤其防止首轮图谱结果在第二轮标准模式下残留混入精排，也防止扩展重检得到的新答案被误写到首轮旧问题的语义缓存键下）；第三是**零信任权限底线**，重检只允许放宽商品过滤，强制归一化并原样保留租户与角色白名单，严禁跨租户越权或绕过 ACL；即便节点内部发生未预期异常，异常分支同样会强制将重检次数加 1、守住权限边界并清空全部 7 个脏字段，从根本上杜绝死循环与越权泄漏。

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

本节点是整个在线查询状态图的终结汇合点，统一承接“正常多路召回生成、无召回友好拒答、上游实体反问/拒答短路、语义缓存命中短路”四类终态流量，并集中完成角标溯源、流式/非流式大模型推理、图片链接提取、会话持久化、语义缓存回写与可观测指标上报。

节点入口先记录本节点起始时间并登记运行状态，再判断状态中是否已存在上游填入的直接答案（如实体多选一反问、库外拒答或语义缓存命中）：若已有答案则完全跳过大模型生成，直接进入收尾持久化与指标上报。若尚无答案，则检查精排文档与改写问题是否为空：任一为空即走无召回拒答分支，直接输出统一友好拒答话术（流式模式下同步推送一条增量 SSE 事件，确保前端收到首字节反馈而非空流），置空图片与引用列表且不调用大模型，彻底杜绝无依据幻觉。

当存在有效精排文档时，节点从 MongoDB 读取含主体名的有效历史对话（助手历史截断至前 50 字符），并构建严格的**角标溯源契约**：只为正文非空的文档按序分配连续角标 `[1][2]...`，自动归类每条证据的来源标签（联网搜索、知识图谱三元组、知识库表格或知识库切片，其中表格按类型标记或竖线表头特征自动识别），同步生成供大模型阅读的参考上下文、供前端展示的结构化引用列表（含 200 字摘要摘录）以及参考来源索引区块，一并注入问答提示词约束模型在结论句末标注真实角标。调用大模型前，节点按需挂载会话级 Langfuse 追踪回调（不可用时静默降级无回调）；流式模式逐块向 SSE 队列推送增量文本并拼接全文，非流式模式则一次性同步获取完整回复。生成完毕后，节点从精排文档链接及正文 Markdown 图片语法中保序去重提取所有图片地址写回状态。

最后阶段执行三项“尽力而为”的旁路收尾动作（任一异常仅记日志，绝不影响答案返回）：一是将助手回复写入 MongoDB 会话历史；二是在同时满足“非缓存命中、有有效召回、答案非空、前置问题向量非空”四个严格条件时，直接复用前置路由阶段算出的向量回写语义缓存（自动排除缓存命中、无召回拒答与反思重检清空向量等场景，避免污染缓存）；三是消费前置路由记录的查询起始时间计算端到端总延迟（缺失时回退本节点耗时），输出结构化指标日志。无论执行是否异常，收尾阶段都会强制结清本节点完成状态，防止前端进度条卡死。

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
