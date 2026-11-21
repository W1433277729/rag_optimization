# RAG 智库架构体检报告

> 本文档汇总 Phase 1 三个审计子智能体对 `processor/import_processor`、`processor/query_processor` 与 `api & utils` 的代码体检结果，按 **P0 / P1 / P2** 优先级合并去重，便于研发团队直接排期修复。

---

## 1. 体检概览

- **问题总数**：去重前 **48** 项，跨模块同因合并去重后 **46** 项（合并 2 组跨模块同根因问题）。
- **优先级分布**：**P0 严重风险 10 项**｜**P1 高优先级风险 25 项**｜**P2 中低优先级隐患 11 项**。

| 审计模块 | 发现问题数（去重前） | P0 | P1 | P2 |
| :--- | :---: | :---: | :---: | :---: |
| `processor/import_processor` | 17 | 4 | 9 | 4 |
| `processor/query_processor` | 16 | 3 | 9 | 4 |
| `api & utils` | 15 | 3 | 8 | 4 |
| **合计（去重前）** | **48** | **10** | **26** | **12** |
| **合计（合并去重后）** | **46** | **10** | **25** | **11** |

---

## 2. P0 严重风险（必须立即修复，共 10 项）

### P0-1. 文件上传接口存在任意路径穿越写入漏洞与内存耗尽风险
- **所属模块**：`api & utils`
- **文件与行号**：`api/file_import_service.py`（L118-L124）
- **问题描述**：`upload_file` 直接拼接客户端传入的 `file.filename` 落盘，未清洗文件名或校验路径边界，攻击者可构造 `../` 或绝对路径实现任意文件写入；`file.filename` 为空会抛异常，且 `await file.read()` 一次性读入整文件无大小/类型限制，存在 OOM DoS 风险。
- **修复建议**：用 `Path(file.filename).name` 提取纯文件名并校验非空与后缀白名单，确认 `resolve()` 后仍位于 `task_local_dir` 内；改为分块流式写盘并强制限制单文件最大字节数。

### P0-2. MinIO 存储桶配置全网匿名可读策略，绕过多租户与 ACL 隔离
- **所属模块**：`api & utils`
- **文件与行号**：`utils/clients/minio_utils.py`（L23-L40）
- **问题描述**：`_create_minio_bucket` 为存储桶设置了 `Principal: "*"` 的公开 `s3:GetObject` 策略，任意未认证用户可直接下载桶内全部对象，彻底破坏多租户与文档级 ACL 隔离。
- **修复建议**：移除匿名公开读策略，保持桶为私有；对外提供资源时，在服务端校验租户与角色权限后生成短时效预签名 URL（`presigned_get_object`）或通过鉴权代理下发。

### P0-3. API 服务缺乏身份鉴权，信任客户端自报租户/角色且历史接口可越权读写删
- **所属模块**：`api & utils`
- **文件与行号**：`api/query_service.py`（L141-L221）、`api/file_import_service.py`（L91-L100）
- **问题描述**：`/query`、`/stream/{session_id}`、`/history/{session_id}`（GET/DELETE）及上传接口均未认证，直接信任客户端自报 `tenant_id` 与 `user_roles`，可伪造租户/管理员越权访问或枚举 `session_id` 窃取/删除他人历史；且两服务均配置 `allow_origins=["*"]`。
- **修复建议**：接入统一认证中间件（JWT/OAuth2），从受信任令牌解析 `tenant_id`/`user_roles` 与用户身份；校验 `/stream` 与 `/history` 的 session 归属权；生产环境收紧 CORS 白名单。

### P0-4. Milvus VARCHAR 截断按字符数而非 UTF-8 字节数计算，中文超长字段必然导致整批入库失败
- **所属模块**：`processor/import_processor`
- **文件与行号**：`processor/import_processor/nodes/node_import_milvus.py`（L59-L65, L172-L188, L253-L256）
- **问题描述**：Milvus `VARCHAR(max_length)` 按 UTF-8 字节数计算（中文 3 字节/字），但 `_truncate_text` 按 `len(text)` 字符数截断；171~512 个中文字符（513~1536 字节）会直接触发字段超长异常导致整批写入失败；且 `tenant_id`(128)、`doc_version`(64) 及 `access_roles` 元素(128) 未做字节截断。
- **修复建议**：参考 `node_import_kg.py` 的 `_clip` 实现，改为按 UTF-8 字节数安全截断所有 VARCHAR 字段及 `ARRAY<VARCHAR>` 元素，同步覆盖 `tenant_id` 与 `doc_version`。

### P0-5. Milvus Schema 中 `part` 字段使用 `DataType.INT8`，单章节超 127 个切片时溢出崩溃
- **所属模块**：`processor/import_processor`
- **文件与行号**：`processor/import_processor/nodes/node_import_milvus.py`（L177）
- **问题描述**：切片序号 `part` 定义为 `DataType.INT8`（上限 127），上游按章节内子块从 1 递增赋值。无多级标题长文档或超长单章节（约 7.6 万字以上）即会触发整型溢出导致整批入库失败。
- **修复建议**：将 `part` 升级为 `DataType.INT32`（存量集合规划平滑迁移或切至新版集合）。

### P0-6. MinIO 图片清理 prefix 缺少尾部斜杠与租户隔离，存在跨文档/跨租户误删图片风险
- **所属模块**：`processor/import_processor`
- **文件与行号**：`processor/import_processor/nodes/node_md_img.py`（L145-L176）
- **问题描述**：删除前缀 `minio_img_dir[1:] + "/" + stem` 存在三处缺陷：1）缺少尾部 `"/"`，导入 `安全手册` 会误删 `安全手册_v2` 全部图片；2）路径不含 `tenant_id`，不同租户同名文档互相覆盖删除；3）`minio_img_dir[1:]` 硬编码假设以 `"/"` 开头。
- **修复建议**：路径与删除 prefix 均纳入 `tenant_id`，规范化斜杠并强制补齐尾部 `"/"`（如 `f"{minio_img_dir.strip('/')}/{tenant_id}/{stem}/"`）。

### P0-7. 图片上传失败时将 Markdown 链接替换为 `None` 且正则易误替换同名后缀图片
- **所属模块**：`processor/import_processor`
- **文件与行号**：`processor/import_processor/nodes/node_md_img.py`（L78-L85, L178-L196）
- **问题描述**：1）MinIO 上传失败跳过该图后未判空即替换为 `![{image_summary}](None)`；2）正则 `r"\!\[.*?\]\(.*?" + re.escape(image_name) + r".*?\)"` 缺路径边界，替换 `1.png` 时会误覆写 `11.png`；3）VL 摘要含 `]` 或换行符会破坏 Markdown 语法。
- **修复建议**：`image_url` 为空时跳过替换；正则增加路径分隔符边界约束（匹配 `/` 或 `(` 后的精确文件名及 `)` 结尾）；写入前清洗摘要中的换行符与中括号。

### P0-8. 实体确认节点历史消息 `None` 切片崩溃且 LLM/JSON 解析缺少异常处理
- **所属模块**：`processor/query_processor`
- **文件与行号**：`processor/query_processor/nodes/node_item_name_confirm.py`（L74-L119）
- **问题描述**：1）L87 对历史消息直接切片 `history_item.get('text')[:50]`，`text` 为 `None` 时抛 `TypeError`；2）`chains.invoke([message])` 无异常捕获且未校验返回值是否为 `dict`；3）未处理 `rewritten_query` 为空串/`None` 或 `item_names` 非列表（字符串会被逐字符向量化）。
- **修复建议**：参考 `node_answer_output._safe_text` 转字符串后再切片；为 `chains.invoke` 增加 `try/except` 与结构归一化（`rewritten_query` 为空回落 `original_query`，`item_names` 强制归一化为 `list[str]`）。

### P0-9. 主体名向量化调用游离于 `try/except` 之外，Embedding 故障直接中断主链路
- **所属模块**：`processor/query_processor`
- **文件与行号**：`processor/query_processor/nodes/node_item_name_confirm.py`（L148-L165）
- **问题描述**：`generate_embeddings(llm_item_names)` 位于 `try/except` 之外，外部 Embedding 超时或报错会直接中断整个查询入口，违背降级设计；且 L165 在循环内重复调用 `get_milvus_client()`。
- **修复建议**：将 `generate_embeddings` 纳入 `try/except` 并校验 `dense`/`sparse` 长度一致，失败降级为空候选；将 `get_milvus_client()` 提至循环外。

### P0-10. 流式模式下命中语义缓存或上游反问/拒答时未推送 SSE DELTA，前端收到空流
- **所属模块**：`processor/query_processor`
- **文件与行号**：`processor/query_processor/nodes/node_answer_output.py`（L462-L495）
- **问题描述**：命中语义缓存（`route_mode="cache_hit"`）或上游已生成反问/拒答 `state["answer"]` 时，`step_1_has_answer(state)` 返回 `True` 直接跳过 L462-L495，导致 `is_stream=True` 时从未推送 `SSEEvent.DELTA`，前端收到空流。
- **修复建议**：当 `step_1_has_answer(state)` 与 `state.get("is_stream")` 均为 `True` 时，主动调用 `push_to_session(session_id, SSEEvent.DELTA, {"delta": state["answer"]})`（加异常捕获）。

---

## 3. P1 高优先级风险（建议尽快修复，共 25 项）

### P1-1. 【跨模块】多节点直接下标访问 State 键，且早退/异常分支遗漏 `add_done_task` 清理
- **涉及模块**：`processor/query_processor`、`processor/import_processor`
- **文件与行号**：
  - `processor/query_processor/nodes/node_web_search_mcp.py`（L108-L135）、`node_item_name_confirm.py`（L283-L306）、`node_search_embedding.py`（L125-L138）、`node_search_embedding_hyde.py`（L143-L177）、`node_rrf.py`（L96-L110）、`node_rerank.py`（L365-L391）
  - `processor/import_processor/nodes/node_entry.py`（L80-L105）
- **问题描述**：查询链路多个节点直接下标访问 `state["session_id"]` / `state["is_stream"]`（缺键抛 `KeyError`），且未用 `try/finally` 保证 `add_done_task` 执行；导入入口节点 `node_entry.py` 在 `local_file_path` 为空或后缀不支持早退时同样遗漏状态更新，且 `.endswith(".md")`/`.endswith(".pdf")` 区分大小写（`.PDF` 被误拒）。
- **修复建议**：统一改为 `state.get(...)` 访问，所有登记运行态的节点均使用 `try/finally` 确保 `add_done_task` 必达；`node_entry.py` 改为 `Path(local_file_path).suffix.lower() in {".md", ".pdf"}`。

### P1-2. 【跨模块】State 混入非 JSON 对象且主链路无保护 `json.dumps(state)`，存在序列化崩溃与日志膨胀风险
- **涉及模块**：`api & utils`、`processor/import_processor`
- **文件与行号**：
  - `api/query_service.py`（L101-L103）
  - `processor/import_processor/nodes/node_pdf_to_md.py`（L31, L231-L233, L249）、`node_md_img.py`（L244）
- **问题描述**：`run_query_graph` 直接调用 `json.dumps(state)` 记录全量状态且未传 `default=str`，一旦 State 混入 `datetime`/`Document`/`numpy`/`Path` 等非 JSON 原生对象即在答案生成后抛 `TypeError` 导致查询失败，且打印全量检索文本与向量造成日志膨胀与敏感信息泄露；导入链路中 `node_pdf_to_md.py` 与 `node_md_img.py` 亦将 `Path` 对象写入 `str` 类型的 State 字段（附带 `node_pdf_to_md.py` L232 重命名后日志误打印旧变量 `md_file_obj`）。
- **修复建议**：日志仅输出脱敏后的关键摘要字段，确需序列化时加 `default=str` 与异常捕获；导入链路写入 State 的路径统一转为 `str(...)`，并修正 L232 日志变量为 `final_md_path_obj`。

### P1-3. 文档切分未识别 HTML 表格与代码块内 `|` 行，且正文切分可能截断代码块与图片语法
- **所属模块**：`processor/import_processor`
- **文件与行号**：`processor/import_processor/nodes/node_document_split.py`（L261-L274, L353-L367）
- **问题描述**：仅以 `^\s*\|` 识别表格且未跟踪代码块状态，MinerU 输出的 HTML `<table>...</table>` 会被 600 字切分器腰斩，代码块中 `|` 开头行被误判为表格强拆；正文切分器亦可能从长图片摘要或代码块中间断开。
- **修复建议**：在 `split_chapter_segments` 中增加代码块围栏（`` ``` ``/`~~~`）与 HTML `<table>` 块状态机并作为受保护片段处理，在文本切分边界保护完整 Markdown 图片语法。

### P1-4. MinerU 接口请求缺少单次超时与空值防御，异常时遗漏任务状态更新
- **所属模块**：`processor/import_processor`
- **文件与行号**：`processor/import_processor/nodes/node_pdf_to_md.py`（L74-L183, L242-L252）
- **问题描述**：`requests.post`/`session.put`/`requests.get` 均未设 `timeout`，对端挂起将令 600s 轮询总超时失效；链式 `.get("data").get(...)[0]` 与 `extract_result['err_msg']` 缺空值/键校验；异常时未更新任务失败状态。
- **修复建议**：为全部 HTTP 请求配置显式 `timeout`；对响应 JSON 增加空值与下标保护；节点外层捕获异常并更新任务失败/完成状态。

### P1-5. PDF 解压目录按文件名 `stem` 固定落盘并先删后建，并发同名导入存在数据竞争
- **所属模块**：`processor/import_processor`
- **文件与行号**：`processor/import_processor/nodes/node_pdf_to_md.py`（L193-L205）
- **问题描述**：按文件名 `stem` 固定生成 zip 与解压目录并执行 `shutil.rmtree`，并发或跨租户导入同名 PDF 时后发任务会删掉先发任务正在读取的目录，导致文件缺失或内容串味。
- **修复建议**：输出目录按 `tenant_id + task_id`（或 `task_id/doc_version`）隔离。

### P1-6. 多模态图片摘要串行调用且无单图异常降级，单图失败导致整篇文档导入中断
- **所属模块**：`processor/import_processor`
- **文件与行号**：`processor/import_processor/nodes/node_md_img.py`（L111-L137）
- **问题描述**：逐张串行调用 VL 模型耗时极长；循环内无 `try/except` 降级，单图超时/报错或 `guess_type` 返回 `None`（如 `.webp`）都会直接中断整篇文档导入并遗漏 `add_done_task`。
- **修复建议**：为单图摘要增加异常降级与默认 MIME 兜底，评估引入有界线程池并发调用。

### P1-7. 知识图谱三元组抽取对全量切片串行调用 LLM 且无限流与预算控制
- **所属模块**：`processor/import_processor`
- **文件与行号**：`processor/import_processor/nodes/node_import_kg.py`（L352-L391）
- **问题描述**：对全量切片逐条串行调用 LLM，未调用 `apply_api_rate_limit()`，无并发与切片数/耗时上限，大文档极易触发 429 限流并严重拖慢离线导入。
- **修复建议**：接入 `apply_api_rate_limit()` 与有界并发控制，设置单文档最大抽取切片数或总耗时预算上限。

### P1-8. 图谱旧版本清理在 `flush` 失败后仍执行删除，且错误附加新版本 `access_roles` 条件
- **所属模块**：`processor/import_processor`
- **文件与行号**：`processor/import_processor/nodes/node_import_kg.py`（L201-L216, L488-L505）
- **问题描述**：1）`flush` 失败仅打告警仍删除旧版本，违背无空窗热切换原则；2）删旧表达式错误附加新版本 `access_roles`，ACL 变更后无交集的旧版本三元组无法清理导致脏读。
- **修复建议**：仅在 `flush` 确认成功后删旧；删旧表达式与 `node_import_milvus.py` 对齐，仅按 `tenant_id + file_title + doc_version != new_version` 过滤。

### P1-9. Milvus 切片向量一次性全量 `insert` 未分批，大文档易触发 gRPC 消息大小超限
- **所属模块**：`processor/import_processor`
- **文件与行号**：`processor/import_processor/nodes/node_import_milvus.py`（L263）、`node_import_kg.py`（L489）
- **问题描述**：全量切片（含 1024 维稠密/稀疏向量与正文）一次性 `milvus_client.insert`，大文档易超过 Milvus 默认 64MB gRPC 消息上限而写入失败。
- **修复建议**：按固定批次（如 100~200 条/批）分批写入，全部批次成功后再 `flush`。

### P1-10. 商品名称识别节点在 `md_path` 为空时崩溃，且缺少空白清洗与字段容量校验
- **所属模块**：`processor/import_processor`
- **文件与行号**：`processor/import_processor/nodes/node_item_name_recognition.py`（L39-L53, L133-L135, L185-L192, L301-L343）
- **问题描述**：1）未校验 `md_path` 非空即执行 `Path(md_path)` 抛 `TypeError`；2）`item_name` 未 `.strip()`，纯空白可绕过判空；3）未截断 `access_roles` 容量(16)及字符串 UTF-8 字节长度；4）早于切片入库即切换 `item_name` 版本，下游失败会导致跨集合版本不一致。
- **修复建议**：校验 `md_path` 非空后再构造 `Path`；对 `item_name` 执行 `.strip()`；统一按 UTF-8 字节截断并限制 `access_roles <= 16`；将版本切换与切片入库对齐。

### P1-11. 同步节点内调用 `asyncio.run` 导致异步服务下联网检索恒定降级且超时过长
- **所属模块**：`processor/query_processor`
- **文件与行号**：`processor/query_processor/nodes/node_web_search_mcp.py`（L40-L129）
- **问题描述**：在 FastAPI/Uvicorn 异步事件循环中调用 `asyncio.run` 会必然抛 `RuntimeError` 导致联网检索 100% 降级为空；每次请求冗余调用 `list_tools()`；`timeout=60` × `3` 次重试可阻塞汇聚屏障长达 180 秒。
- **修复建议**：改为 `async def` 节点或通过独立线程/复用异步客户端执行；移除冗余 `list_tools()`；单次超时收敛至 3~8 秒、重试降为 1 次。

### P1-12. 实体确认节点读写 MongoDB 历史记录无异常保护，旁路故障会中断主链路
- **所属模块**：`processor/query_processor`
- **文件与行号**：`processor/query_processor/nodes/node_item_name_confirm.py`（L43-L51, L268）
- **问题描述**：`get_recent_messages` 与 `save_chat_message` 均未包裹 `try/except`，MongoDB 瞬时抖动会直接中断在线问答主链路。
- **修复建议**：为历史读写增加 `try/except` 降级保护（读失败按空历史继续，写失败仅记告警）。

### P1-13. HyDE 额外串行 LLM 调用阻塞主检索汇聚屏障，重检时最多触发 4 次串行 LLM
- **所属模块**：`processor/query_processor`
- **文件与行号**：`processor/query_processor/nodes/node_search_embedding_hyde.py`（L37-L54）
- **问题描述**：前置实体确认已串行调用 LLM，HyDE 又串行调用 LLM 且 `node_rrf` 汇聚屏障需等待其完成；触发反思重检时 HyDE 再次调用，单次查询最多 4 次串行 LLM 调用，显著拖慢首字延迟。
- **修复建议**：将 HyDE 假设性答案合并进 `node_item_name_confirm` 的同一次 JSON 输出，或在重检轮次跳过 HyDE LLM 调用并设置独立短超时预算。

### P1-14. 多节点重复计算同一问题 Embedding，未复用路由阶段已生成的查询向量
- **所属模块**：`processor/query_processor`
- **文件与行号**：`processor/query_processor/nodes/node_search_embedding.py`（L46-L51）、`node_intent_router.py`（L226）、`node_query_kg.py`（L65）
- **问题描述**：`node_intent_router` 计算了查询向量但丢弃 `sparse` 向量，下游 `node_search_embedding` 与 `node_query_kg` 未复用已有向量，对同一问题重复执行 2~3 次 BGE-M3 Embedding。
- **修复建议**：在 `QueryGraphState` 中同步缓存 `query_sparse_vector`，下游节点非空时直接复用，仅在重检清空后重算。

### P1-15. 精排按 512 token 硬截断并原地覆盖 `chunk["text"]`，导致无父块文档正文与图片链接丢失
- **所属模块**：`processor/query_processor`
- **文件与行号**：`processor/query_processor/nodes/node_rerank.py`（L21, L148-L167）
- **问题描述**：硬编码 `RERANK_MAX_INPUT_TOKENS = 512` 并将超长文本按约 350 字截断后直接原地覆盖 `chunk["text"]`，导致无 `parent_id` 的文档（Web/KG 及缺父块切片）送给 LLM 的上下文永久残缺、图片链接丢失。
- **修复建议**：仅对送入 Reranker 的输入对做临时截断，禁止覆盖写回 `chunk["text"]`；按实际模型窗口配置 token 上限。

### P1-16. 精排单条文档返回 `numpy.float32` 标量时归一化失败，触发全零降级与误重检
- **所属模块**：`processor/query_processor`
- **文件与行号**：`processor/query_processor/nodes/node_rerank.py`（L206-L223）
- **问题描述**：`_normalize_scores` 仅判断 `isinstance(scores, (int, float))`，仅召回 1 条文档且返回 `numpy.float32` 0 维标量时会抛 `TypeError`，分数被置 `0.0` 并误触发低分反思重检。
- **修复建议**：兼容 `numbers.Real` 或 0 维数组（如 `hasattr(scores, "ndim") and scores.ndim == 0` 调用 `scores.item()`）。

### P1-17. `reranked_docs` 非空但正文全空时未触发拒答，且可能将无依据答案写入语义缓存
- **所属模块**：`processor/query_processor`
- **文件与行号**：`processor/query_processor/nodes/node_answer_output.py`（L468-L508）
- **问题描述**：仅校验 `reranked_docs` 非空，若文档正文全为空则 `citations` 为空但仍继续调用 LLM，且 `step_8_store_semantic_cache` 会把基于空上下文生成的拒答或幻觉写入语义缓存造成污染。
- **修复建议**：构建上下文后若 `not citations` 直接走友好拒答分支；缓存写入前增加 `if not citations:` 拦截。

### P1-18. 答案生成 LLM 调用缺少异常兜底，且流式 `chunk.content` 未做非字符串防护
- **所属模块**：`processor/query_processor`
- **文件与行号**：`processor/query_processor/nodes/node_answer_output.py`（L300-L325）
- **问题描述**：`llm_model.stream`/`invoke` 缺少 `try/except`，且流式循环直接 `answer += chunk.content`，遇到 `None` 或结构化 `list` 分片会抛 `TypeError` 中断响应。
- **修复建议**：对 `chunk.content` 做空值与类型归一化（`None` 跳过、`list` 提取文本块），为 LLM 调用增加异常兜底并返回友好提示。

### P1-19. SSE 会话队列存在并发删除竞态、重复清空及未连接内存泄漏风险
- **所属模块**：`api & utils`
- **文件与行号**：`utils/sse_utils.py`（L19-L124）、`api/query_service.py`（L89, L158）
- **问题描述**：`_session_stream` 无锁保护；旧连接 `finally` 无条件 `remove_sse_queue(session_id)` 会误删新请求队列；`/query` 与后台任务重复调用 `create_sse_queue` 导致后者排空已有事件；未连接 `/stream` 的队列永不回收造成内存泄漏。
- **修复建议**：加 `threading.Lock`，按队列对象引用比对删除（仅当 `_session_stream.get(sid) is stream_queue` 时 pop）或引入独立 `request_id`；避免后台重复 drain；增加队列 TTL 自动回收。

### P1-20. 滑动窗口限流器缺少线程锁保护，高并发下可能触发 `IndexError` 崩溃
- **所属模块**：`api & utils`
- **文件与行号**：`utils/rate_limit_utils.py`（L9-L45）
- **问题描述**：全局 `_GLOBAL_REQUEST_TIMES = deque()` 在多线程并发调用 `apply_api_rate_limit` 时无锁保护，窗口边界并发 `popleft()` 或读取 `[0]` 会直接触发 `IndexError`。
- **修复建议**：引入模块级 `threading.Lock` 保护队列读写，计算完 `sleep_duration` 后先释放锁再 `time.sleep`，醒来后加锁重试校验。

### P1-21. 内存态任务状态追踪存在多线程竞态且缺少过期清理导致内存泄漏
- **所属模块**：`api & utils`
- **文件与行号**：`utils/task_utils.py`（L9-L189）、`api/file_import_service.py`
- **问题描述**：4 个全局任务状态字典及其 list 均无锁保护，并发读写与 `clear_task` 间存在竞态（`KeyError`）；文件导入每次生成新 UUID 却从未清理，服务长期运行必然内存泄漏。
- **修复建议**：增加 `threading.RLock` 保护，并为已结束任务增加 TTL/LRU 自动清理（或迁移至 Redis 支持多进程部署）。

### P1-22. 更新历史消息覆盖原始时间戳且查询缺少二级排序键，可能导致多轮对话乱序
- **所属模块**：`api & utils`
- **文件与行号**：`utils/clients/mongo_history_utils.py`（L129-L157, L209-L214）
- **问题描述**：按 `message_id` 更新消息时会覆盖原始 `ts` 为当前时间导致历史时序错乱；`get_recent_messages` 仅按 `ts` 单字段排序，同毫秒连续写入的 user/assistant 消息顺序不确定。
- **修复建议**：更新消息时保留原始 `ts`（另存 `updated_at`）；查询改为 `.sort([("ts", DESCENDING), ("_id", DESCENDING)])` 确保时序稳定。

### P1-23. 大模型与外部客户端单例初始化无线程锁，并发冷启动可能重复加载引发 OOM
- **所属模块**：`api & utils`
- **文件与行号**：`utils/lm/embedding_utils.py`（L280-L330）、`utils/lm/reranker_utils.py`（L211-L230）、`utils/clients/milvus_utils.py`（L9-L30）、`utils/clients/minio_utils.py`（L44-L50）、`utils/lm/lm_utils.py`（L55-L103）
- **问题描述**：所有重型模型（BGE-M3、Reranker）与外部客户端的全局懒加载单例均未加锁，高并发冷启动会重复加载多份模型权重引发 GPU/主机内存 OOM。
- **修复建议**：统一引入 `threading.Lock` + 双重检查锁（Double-Checked Locking）保护单例初始化。

### P1-24. Reranker 远程响应索引缺少边界校验且 `remote` 模式下计算 token 误加载本地模型
- **所属模块**：`api & utils`
- **文件与行号**：`utils/lm/reranker_utils.py`（L122-L131, L233-L250）
- **问题描述**：1）`_extract_scores` 未校验 `0 <= idx < expected` 且未捕获 `IndexError`，远程返回越界或负数索引会导致崩溃或静默错位；2）`compute_token_number` 未判断 `mode == "remote"`，直接调用 `get_reranker_model()` 误加载本地重型模型。
- **修复建议**：显式校验索引范围与去重；`remote` 模式下 `compute_token_number` 走轻量估算或仅加载 tokenizer，禁止实例化完整本地模型。

### P1-25. MongoDB 父文档库遇任意异常即无锁关闭全局连接，易引发并发雪崩降级
- **所属模块**：`api & utils`
- **文件与行号**：`utils/clients/mongo_parent_store.py`（L68-L80, L160-L163）
- **问题描述**：`_handle_error` 捕获任意异常（含普通业务错误）即无锁调用 `_reset_connection()` 关闭全局共享 `MongoClient` 并强制全进程冷却 60 秒，单请求偶发错误会中断其他并发线程引发雪崩。
- **修复建议**：对 `_reset_connection()` 加 `_lock` 保护，并仅针对连接/超时类异常（`AutoReconnect`/`NetworkTimeout`/`ServerSelectionTimeoutError`）执行重连冷却。

---

## 4. P2 中低优先级隐患（建议排期治理，共 11 项）

### P2-1. 图谱集合 Schema 校验仅兼容扁平字典形态，部分 pymilvus 版本会误判跳过入库
- **所属模块**：`processor/import_processor`
- **文件与行号**：`processor/import_processor/nodes/node_import_kg.py`（L280-L295）
- **问题描述**：仅通过 `(desc or {}).get("fields", [])` 提取字段名，未兼容 `desc["schema"]["fields"]` 或 `FieldSchema` 对象，部分 pymilvus 版本下会误判缺字段并静默跳过入库。
- **修复建议**：复用 `node_import_milvus.py` 的 `_extract_field_names` 多形态兼容逻辑。

### P2-2. 向量化节点存在 `task_id`/`md_path` 空值脆弱性及日志打印全量向量膨胀隐患
- **所属模块**：`processor/import_processor`
- **文件与行号**：`processor/import_processor/nodes/node_bge_embedding.py`（L54-L56, L105-L127）、`node_import_milvus.py`（L356, L409）
- **问题描述**：直接下标访问 `state['task_id']`、未判空执行 `Path(md_path)`；原地向 `chunks` 写入 1024 维向量共享引用，且 INFO 日志直接打印含全量向量的样例切片导致日志严重膨胀。
- **修复建议**：改用 `state.get("task_id")` 并校验 `md_path` 非空；INFO 日志移除完整向量数组，必要时浅拷贝切片字典。

### P2-3. `md_path` 为空时备份 JSON 异常且空正文章节会写入无子块的孤儿父文档
- **所属模块**：`processor/import_processor`
- **文件与行号**：`processor/import_processor/nodes/node_document_split.py`（L83-L96, L444-L483, L510-L517）
- **问题描述**：仅传 `md_content` 而 `md_path` 为空时 `Path(md_path)` 抛 `TypeError` 或在当前目录意外落盘 `.json`；仅含标题无正文的章节会写入 `chunk_count=0` 的孤儿父文档。
- **修复建议**：仅在 `md_path` 非空时备份 JSON；跳过无子块的空章节父文档，并在 `child_chunks` 为空时优雅短路。

### P2-4. 精排三路对齐丢弃 Milvus 切片的 `part` 字段，导致下游表格来源识别部分失效
- **所属模块**：`processor/query_processor`
- **文件与行号**：`processor/query_processor/nodes/node_rerank.py`（L60-L74）
- **问题描述**：构建 `merged_list` 时遗漏透传 Milvus 返回的 `"part"` 字段，导致下游 `node_answer_output.py` 中 `part == "table"` 的表格来源判定恒为 `False`。
- **修复建议**：在 `step_2_merge_rrf_and_web` 中补齐 `"part": chunk.get("part")` 透传。

### P2-5. 精排模型故障降级（全 0 分）时仍触发整轮反思重检，放大故障期间延迟与开销
- **所属模块**：`processor/query_processor`
- **文件与行号**：`processor/query_processor/nodes/node_query_expand_retry.py`（L123-L137）
- **问题描述**：Reranker 不可用时全部分数降级为 `0.0`，`should_retry` 仍判定低于 `0.40` 并触发完整四路重检，成倍放大故障期延迟与外部 API 费用。
- **修复建议**：模型故障降级时在 State 中标记 `rerank_degraded=True`，`should_retry` 对该场景跳过无效重检。

### P2-6. 每次 `deep_kg` 查询均同步执行两次 Milvus 元数据 RPC 校验，增加固定延迟
- **所属模块**：`processor/query_processor`
- **文件与行号**：`processor/query_processor/nodes/node_query_kg.py`（L96-L137）
- **问题描述**：每次在线 `deep_kg` 查询均同步调用 `has_collection` 与 `describe_collection`，增加固定网络往返延迟与 Master 压力。
- **修复建议**：对集合存在性与 Schema 校验结果增加进程级 TTL 缓存（如 5~10 分钟），仅在未命中或报 Schema 异常时刷新。

### P2-7. RRF 节点原地污染上游切片分值并返回完整 state，违背 LangGraph 增量更新约定
- **所属模块**：`processor/query_processor`
- **文件与行号**：`processor/query_processor/nodes/node_rrf.py`（L71-L111）、`node_rerank.py`（L389-L392）
- **问题描述**：直接原地修改 `chunk["score"]` 污染上游原始相似度，且返回完整 `state` 字典而非增量更新键，后续调整并行图拓扑易引发写冲突。
- **修复建议**：写入分值前浅拷贝 `dict(chunk)`（修正拼写 `socre_dict` -> `score_dict`），节点返回值改为增量字典 `{"rrf_chunks": rrf_chunks}`。

### P2-8. Milvus 混合搜索日志未判空直接访问 `res[0]`，空结果会被误判为检索失败
- **所属模块**：`api & utils`
- **文件与行号**：`utils/clients/milvus_utils.py`（L189-L202）
- **问题描述**：打印命中数时直接计算 `len(res[0])`，底层返回空列表会抛 `IndexError` 并被外层 `except` 误判为搜索失败返回 `None`。
- **修复建议**：改为 `hit_count = len(res[0]) if res and len(res) > 0 else 0`。

### P2-9. 模型路径、服务端口、集合名及缓存参数存在多处硬编码配置隐患
- **所属模块**：`api & utils`
- **文件与行号**：`utils/download_model/download_bgem3.py`（L4）、`download_reranker.py`（L3-L8）、`api/file_import_service.py`（L173）、`api/query_service.py`（L224）、`utils/cache/semantic_cache.py`（L47-L54）、`utils/clients/mongo_parent_store.py`（L31-L38）
- **问题描述**：Windows 绝对路径、服务 `127.0.0.1`/端口、Mongo 集合名与超时、语义缓存容量/TTL/阈值等散落硬编码，影响容器化部署与环境切换。
- **修复建议**：统一收敛至环境变量或 `common/config` 配置模块并提供合理默认值。

### P2-10. LLM 客户端温度配置使用 `or` 兜底导致 `0.0` 被错误覆盖为 `0.1`
- **所属模块**：`api & utils`
- **文件与行号**：`utils/lm/lm_utils.py`（L48-L88）
- **问题描述**：`lm_config.llm_temperature or 0.1` 在 Python 中将合法的 `0.0`（RAG 降幻觉常用配置）视为假值覆盖为 `0.1`；L48 同时硬编码兜底模型名 `"qwen3-32b"`。
- **修复建议**：改为 `lm_config.llm_temperature if lm_config.llm_temperature is not None else 0.1`，默认模型名交由配置类统一管理。

### P2-11. MongoDB 历史库未配置连接超时与环境变量校验，存在长阻塞风险
- **所属模块**：`api & utils`
- **文件与行号**：`utils/clients/mongo_history_utils.py`（L34-L49, L148）
- **问题描述**：未校验 `MONGO_URL`/`MONGO_DB_NAME` 非空，硬编码集合名 `"chat_message"`，未配置 `serverSelectionTimeoutMS`/`connectTimeoutMS`/`socketTimeoutMS`（默认 30s 长阻塞）；`ObjectId(message_id)` 未捕获 `InvalidId`。
- **修复建议**：初始化前显式校验环境变量，配置 2000~5000ms 连接与读写超时，集合名可配置，并对 `ObjectId` 转换与写入增加异常捕获。

---

## 5. 一句话修复路线建议

**先堵安全与数据损坏红线（P0：上传路径穿越、API 鉴权、MinIO 私有化与前缀隔离、Milvus 字节截断与 INT32 升级、流式空流与入口空值崩溃），再补并发锁/超时/降级与性能瓶颈（P1：单例/限流/SSE/任务态加锁、异步事件循环与去重 Embedding、State 序列化与状态清理），最后统一收敛配置、Schema 兼容与图状态规范（P2）。**
