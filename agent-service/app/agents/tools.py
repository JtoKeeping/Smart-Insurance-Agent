from decimal import Decimal

from langchain.tools import tool,ToolRuntime
from fastapi.encoders import jsonable_encoder
from langgraph.types import interrupt
from app.agents.schemas import InsuranceAgentContext
from app.infra.database import AsyncSessionFactory
from app.modules.insurance_plan.schemas import InsurancePlanCreate
from app.modules.product.models import Product
from app.modules.product.service import ProductService
from app.rag.models import ParentChunk
from app.modules.insurance_plan.service import InsurancePlanService


@tool
async def query_candidate_products(
    categories: list[str],
    premium_min: Decimal | None = None,
    limit_per_category: int = 5,
) -> list[dict]:
    """根据险种和保费条件查询可用于推荐的候选保险产品。

    当用户咨询具体保险产品或需要保险产品推荐时使用。

    Args:
        categories: 产品分类列表，可选值为 medical、
            critical_illness、life、accident。
        premium_min: 最低保费上限，可选参数，只返回最低保费小于该值的产品。
        limit_per_category: 每个险种最多返回的产品数量，可选参数，默认5。
    """

    async with AsyncSessionFactory() as session:
        service = ProductService(session)
        products = await service.list_candidates(
            categories=categories,
            premium_min=premium_min,
            limit_per_category=limit_per_category,
        )
    # 把结果转为JSON返回给LLM，方便LLM阅读
    return jsonable_encoder(products)

@tool
async def retrieve_insurance_clause(
    query: str,
    k: int,
    product_id: int
):
    """查询指定保险产品的条款内容。

    Args:
        query: 需要从保险条款中查询的问题。
        k: 返回的文档的数量
        product_id: 保险产品ID。
    """

    # 1.导入Retriever
    from app.rag import retriever

    # 2.检索
    chunks: list[ParentChunk] = await retriever.retrieve(query, k, product_id)

    # 3.把查询到的ParentChunk变成字符串
    results = [
        f"section_path: {chunk.section_path}\n content:{chunk.content}"
        for chunk in chunks
    ]

    return results


@tool
async def save_insurance_plan(
        plan: InsurancePlanCreate,
        runtime: ToolRuntime[InsuranceAgentContext],
) -> dict[str, str]:
    """请用户确认后，保存当前保险推荐方案。"""

    # 1.先中断，把方案交给用户确认（此时不要做任何写库操作）
    decision = interrupt(
        {
            "plan": plan.model_dump(mode="json"),
            "confirm_info": "是否确认保存这份保险推荐方案？",
            "action": ["approve","reject"],
        }
    )

    # 2.用户拒绝，直接返回，不写库
    if not isinstance(decision, dict) or decision.get("action") != "approve":
        reason = decision.get("reject_reason") if isinstance(decision, dict) else None
        return {
            "message": f"用户取消保存保险方案，原因:{reason}",
            "user_decision": {"action": "reject", "reject_reason": reason or ""}
        }


    # 3.用户确认后，再写库
    async with AsyncSessionFactory() as session:
        service = InsurancePlanService(session)
        plan_id= await service.create_plan(
            user_id = runtime.context.user_id,
            data=plan,
        )

    return {
        "plan_id": str(plan_id),
        "message": "保险方案保存成功",
        "user_decision": {"action": "approve"},
    }
