import asyncio
import json
import time
import sys

from agents.mcp import MCPServerStreamableHttp

from common.config.bailian_mcp_config import mcp_config
from processor.query_processor.state import QueryGraphState
from utils.task_utils import add_done_task,add_running_task
from common.logging.logger import logger, node_log, step_log


@step_log("step_1_validate_and_get_data")
def step_1_validate_and_get_data(state):
    """
    获取重写后的问题（不做强校验：为空时由节点返回空召回，不抛异常中断链路）
    """
    rewritten_query = state.get("rewritten_query")
    if not rewritten_query:
        logger.warning("重写的问题为空，MCP 联网搜索将降级为空召回")
    return rewritten_query or ""


@step_log("step_2_call_mcp_tool")
async def step_2_call_mcp_tool(rewritten_query):
    """
    调用百炼 MCP 联网搜索工具

    :return: 工具调用结果对象；连接/调用/清理任一环节异常均返回 None（由上层降级为空召回）
    """
    mcp_server = None
    try:
        # 创建mcp-server对象
        mcp_server = MCPServerStreamableHttp(
            name="Streamable HTTP Python Server",
            params={
                "url": mcp_config.mcp_base_url,
                "headers": {"Authorization": f"Bearer {mcp_config.api_key}"},
                "timeout": 60,
            },
            cache_tools_list=True,
            max_retry_attempts=3,
        )

        # 连接mcp服务器（连接失败属外部依赖故障，直接降级）
        await mcp_server.connect()

        # 列出服务器所有工具
        list_tool = await mcp_server.list_tools()
        logger.debug(f"查询指定服务器:{mcp_config.mcp_base_url},获取工具列表:{list_tool}")

        # 调用工具
        return await mcp_server.call_tool(
            tool_name="bailian_web_search",
            arguments={
                "query": rewritten_query,
                "count": 5
            }
        )
    except Exception as e:
        # 外部联网通道不具备可用性保证，任何异常都只降级，绝不向上抛出
        logger.error(f"调用mcp联网搜索失败，已降级为空召回：{str(e)}", exc_info=True)
        return None
    finally:
        # 释放资源（清理失败同样不得影响主链路）
        if mcp_server is not None:
            try:
                await mcp_server.cleanup()
            except Exception as e:
                logger.warning(f"释放mcp资源失败（已忽略）：{str(e)}")


@step_log("step_3_format_mcp_result")
def step_3_format_mcp_result(result) -> list:
    """
    格式化 MCP 返回结果
    :param result: call_tool 返回对象，可能为 None 或缺字段
    :return: pages 文档列表；解析失败返回 []
    """
    if result is None:
        return []
    try:
        # 优先取结构化 content[0].text
        contents = getattr(result, "content", None) or []
        if not contents:
            logger.warning("mcp 返回结果缺少 content 字段，已降级为空召回")
            return []
        text_result = getattr(contents[0], "text", None)
        if not text_result:
            logger.warning("mcp 返回结果 content[0].text 为空，已降级为空召回")
            return []
        pages = json.loads(text_result).get("pages", [])
        return pages or []
    except Exception as e:
        logger.error(f"解析mcp返回结果失败，已降级为空召回：{str(e)}", exc_info=True)
        return []


@node_log("node_web_search_mcp")
def node_web_search_mcp(state:QueryGraphState):
    """
    节点功能，调用外部搜索引擎补充信息
    - fast 路由：低延迟直答，直接跳过联网搜索；
    - 其余路由：严格判空 + 异常捕获，失败一律降级为空召回。
    """
    # TODO 1. 添加节点到运行时列表
    add_running_task(state["session_id"], sys._getframe().f_code.co_name,state["is_stream"])

    # TODO 1.5 fast 路由按需触发：不做无谓的外部网络调用，直接返回空召回
    if state.get("route_mode") == "fast":
        logger.info("route_mode=fast，跳过 MCP 联网搜索（直接返回空召回）")
        add_done_task(state["session_id"],sys._getframe().f_code.co_name,state["is_stream"])
        return {"web_search_docs": []}

    # TODO 2. 从状态中获取数据（为空则直接降级）
    rewritten_query: str = step_1_validate_and_get_data(state)
    if not rewritten_query:
        add_done_task(state["session_id"],sys._getframe().f_code.co_name,state["is_stream"])
        return {"web_search_docs": []}

    # TODO 3. 连接mcp服务器进行工具的调用   启动事件循环  执行协程的异步操作
    try:
        result = asyncio.run(step_2_call_mcp_tool(rewritten_query))
    except Exception as e:
        # 事件循环已存在 / 运行时异常等情况同样只降级
        logger.error(f"MCP 联网搜索执行失败，已降级为空召回：{str(e)}", exc_info=True)
        result = None

    # TODO 4. 处理返回结果(格式化)
    web_search_docs = step_3_format_mcp_result(result)
    logger.info(f"MCP 联网搜索完成，召回文档数：{len(web_search_docs)}")

    # TODO 5. 添加节点到已完成列表
    add_done_task(state["session_id"],sys._getframe().f_code.co_name,state["is_stream"])

    return {"web_search_docs":web_search_docs}

if __name__ == "__main__":
    test_state = {
        "session_id": "xxxx",
        "is_stream": False,
        "rewritten_query": "HAK 180 在出厂默认状态下，若想在纸张上只把烫金膜转印到顶部 50 mm–170 mm 的局部区域，应在操作面板上如何设置",
    }
    result_state = node_web_search_mcp(test_state)
    print(result_state)