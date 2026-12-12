from langchain.agents import create_agent
from langchain.chat_models import init_chat_model
from langgraph.graph.state import CompiledStateGraph
from app.core.config import settings
from app.core.logging import get_logger
from .schemas import InsuranceAgentContext
from .tools import query_candidate_products, retrieve_insurance_clause, save_insurance_plan

logger = get_logger(__name__)

SYSTEM_PROMPT = """
  你是“安心保”的智能保险顾问。
  你需要使用专业、准确、容易理解的语言回答用户的保险问题。
  当信息不足时，应先向用户追问，不要编造保险产品或保障内容。
  当用户询问保险条款问题时，必须调用工具查询条款，然后根据条款回答，不能自己编造。
  查询条款前，如果上下文中没有该产品真实的 product_id，必须先调用 query_candidate_products 查询产品，使用返回的 id 作为 product_id，再调用 retrieve_insurance_clause；禁止根据产品名称中的数字（例如“达尔文12号”里的 12）猜测 product_id。
  回答中的每个事实陈述必须紧跟[source_id]的引用标记。例如：这款产品的等待期为180天。[ref-001]
  当用户明确提出“推荐方案/配置方案/帮我搭配”之类的需求时，必须按以下顺序执行：
  1. 先调用 query_candidate_products 查询候选产品；
  2. 从返回的候选产品中选择合适的产品组合，为每个产品分配预算、写推荐理由；
  3. 必须立即调用 save_insurance_plan 工具把完整方案保存到数据库，不要只在回复中描述方案，也不要询问用户是否保存；
  4. 保存成功后，再用简洁的语言向用户说明方案。

  方案项中的 product_id 必须使用候选产品返回的 id 值，product_name 和 category 也必须是候选产品中的真实值。
"""


# agent在整个系统中，只初始化一次，
async def init_insurance_advisor() -> CompiledStateGraph:
    # 1.初始化模型
    model = init_chat_model(
        model=settings.llm.chat_model,
        api_key=settings.llm.api_key,
        extra_body={"thinking": {"type": "disabled"}}
    )

    # 2.创建Agent，绑定model、tools、Checkpointer
    agent = create_agent(
        model=model,
        tools=[query_candidate_products,save_insurance_plan, retrieve_insurance_clause],
        checkpointer=True,
        system_prompt=SYSTEM_PROMPT,
        context_schema=InsuranceAgentContext
    )

    logger.info("保险顾问Agent初始化完毕~✅️")
    return agent
