import time
import sys

from common.config.milvus_config import milvus_config
from common.logging.logger import logger, node_log, step_log
from processor.query_processor.state import QueryGraphState
from utils.clients.milvus_expr_builder import build_milvus_filter
from utils.clients.milvus_utils import create_hybrid_search_requests, hybrid_search, get_milvus_client
from utils.lm.embedding_utils import generate_embeddings
from utils.task_utils import add_done_task,add_running_task


@step_log("step_1_validate_and_get_data")
def step_1_validate_and_get_data(state):
    """
    获取并校验检索所需参数

    - rewritten_query 为空：无法向量化，交由节点降级返回空召回（不抛 ValueError）；
    - item_names 为空：允许！此时只按 tenant + ACL 过滤检索全量可见切片，
      绝不能因此抛异常中断主问答链路（实体未锁定时依然要能召回）。
    """
    item_names = state.get("item_names") or []
    rewritten_query = state.get("rewritten_query")

    if not rewritten_query:
        logger.warning(f"rewritten_query为空，向量检索将降级为空召回，rewritten_query={rewritten_query}")
    if not item_names:
        logger.info("item_names为空，向量检索仅按 tenant_id + is_active + ACL 过滤（不做商品名收敛）")

    return item_names, rewritten_query


@step_log("step_2_select_chunks_in_milvus")
def step_2_select_chunks_in_milvus(item_names:list[str], rewritten_query, tenant_id=None, user_roles=None):
    """
        向量化搜索
    :param item_names:              商品名列表，可为空（为空时不拼入 item_name 条件）
    :param rewritten_query:         重写后的问题
    :param tenant_id:               租户标识（state["tenant_id"]）
    :param user_roles:              用户角色集合（state["user_roles"]）
    :return:   real_response  list[{id:xx,distance:xxx,entity:{}},{},{}]；任何异常降级为空列表
    """
    if not rewritten_query:
        return []

    try:
        # 生成向量数据
        result = generate_embeddings([rewritten_query])
        dense_vector = result.get("dense")[0]
        sparse_vector = result.get("sparse")[0]

        # ACL 前置过滤表达式：tenant_id + is_active + access_roles 在 ANN 最底层生效，
        # 统一走 builder，严禁手写 f-string 拼接用户输入；item_names 为空时自动省略商品条件
        expr = build_milvus_filter(
            tenant_id=tenant_id,
            user_roles=user_roles,
            item_names=item_names,
            only_active=True,
        )
        logger.debug(f"node_search_embedding 最终 Milvus 过滤表达式：{expr}")

        # 封装AnnSearchRequest列表
        reqs_list = create_hybrid_search_requests(
            dense_vector=dense_vector,
            sparse_vector=sparse_vector,
            expr=expr
        )

        # 执行混合检索
        response = hybrid_search(
            client = get_milvus_client(),
            collection_name= milvus_config.chunks_collection,
            reqs= reqs_list,
            ranker_weights=(0.5,0.5),
            norm_score=True,
            output_fields=[
                "chunk_id",
                "content",
                "title",
                "parent_title",
                "parent_id",
                "file_title",
                "item_name",
                "part"
            ]
        )

        if not response:
            return []

        return response[0]
    except Exception as e:
        # 单一检索通道失败必须降级为空召回，严禁抛异常中断主问答链路
        logger.error(f"node_search_embedding 向量检索失败，已降级为空召回：{e}", exc_info=True)
        return []


@step_log("step_3_after_deal_milvus_result")
def step_3_after_deal_milvus_result(real_response):
    """
        将向量化的查询结果进行格式化 [{id:xx,distance:xxx,entity:{"chunk_id":xxx,"content":xx...}},{},{}]
    :param real_response:
    :return:
    """
    # 用于接收格式化的结果
    embedding_chunks: list[dict] = []
    if real_response:
        for item in real_response:
            chunk = item.get("entity") or {}
            if not chunk:
                continue
            chunk["score"] = item.get("distance")
            chunk["type"] = "milvus"
            embedding_chunks.append(chunk)
    logger.info(f"完成了问题向量检索!检索的数量:{len(embedding_chunks)}")
    return embedding_chunks


@node_log("node_search_embedding")
def node_search_embedding(state:QueryGraphState):
    """
    节点功能：进行向量内容检索
    """
    # TODO 1. 将节点加入到运行时列表
    add_running_task(state.get("session_id"),sys._getframe().f_code.co_name,state.get("is_stream"))
    # TODO 2. 从状态中获取数据并进行校验
    item_names, rewritten_query = step_1_validate_and_get_data(state)
    # TODO 3. 向量化搜索
    real_response: list[dict] = step_2_select_chunks_in_milvus(
        item_names,
        rewritten_query,
        tenant_id=state.get("tenant_id"),
        user_roles=state.get("user_roles"),
    )
    # TODO 4. 格式化数据
    embedding_chunks = step_3_after_deal_milvus_result(real_response)
    # TODO 5. 将节点加入到已完成列表
    add_done_task(state.get("session_id"),sys._getframe().f_code.co_name,state.get("is_stream"))
    return {"embedding_chunks":embedding_chunks}

if __name__ == "__main__":
    # 模拟测试数据，注意：虽然函数注解是QueryGraphState，测试直接传dict也可以
    test_state = {
        "session_id": "test_search_embedding_001",
        "rewritten_query": "电源线 请勿将设备连接到受墙壁开关或自",  # 模拟改写后的查询
        "item_names": ["HAK 180 烫金机"],              # 模拟已确认的商品名
        "is_stream": False
    }

    print("\n>>> 开始测试 node_search_embedding 节点...")
    try:
        # 执行节点函数
        result = node_search_embedding(test_state)
        logger.info(f"检索结果汇总：{result}")
        # 验证结果
        chunks = result.get("embedding_chunks", [])
        print(f"\n>>> 测试完成！检索到 {len(chunks)} 条结果")

        if chunks:
            print("\n>>> Top 1 结果详情:")
            top1 = chunks[0]
            # 【扁平化业务字段，不再读取entity嵌套】
            print(f"chunk_id: {top1.get('chunk_id')}")
            print(f"score(相似度): {top1.get('score')}")
            print(f"type: {top1.get('type')}")
            print(f"Item Name: {top1.get('item_name')}")
            print(f"file_title: {top1.get('file_title')}")
            print(f"Content Preview: {top1.get('content', '')[:120]}...")
        else:
            print("\n>>> 警告：未检索到任何结果，请检查：")
            print("   1.Milvus集合是否存在对应item_name='HAK 180 烫金机'的数据")
            print("   2.环境变量 CHUNKS_COLLECTION 是否配置正确")
            print("   3.filter expr表达式日志，确认过滤条件是否符合预期")

    except Exception as e:
        logger.error(f"测试运行失败: {e}", exc_info=True)
