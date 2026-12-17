from uuid import UUID
import json
import re
from langchain_core.messages import HumanMessage, AIMessage,ToolMessage
from langgraph.graph.state import CompiledStateGraph
from sqlalchemy.ext.asyncio import AsyncSession

from .exceptions import ChatThreadNotFound
from .repository import ChatThreadRepository
from .models import ChatThread
from .schemas import ChatHistoryResponse, ChatMessageResponse

CONFIRM_QUESTION = "是否确认保存这份保险推荐方案？"

CATEGORY_LABELS = {
    "medical": "百万医疗险",
    "critical_illness": "重疾险",
    "accident": "意外险",
    "life": "寿险",
}


def _money(value) -> str:
    if value is None or value == "":
        return "-"
    try:
        return f"{float(value):,.0f}"
    except (TypeError, ValueError):
        return str(value)


def format_plan_preview(plan: dict) -> str:
    """把 save_insurance_plan 的工具参数渲染成 Markdown 方案预览"""
    if not isinstance(plan, dict) or not plan:
        return ""

    lines = [f"**方案：{plan.get('plan_name') or '保险方案'}**"]

    if plan.get("summary"):
        lines += ["", str(plan["summary"])]

    items = plan.get("items") or []
    if items:
        lines += [
            "",
            "| 优先级 | 产品 | 险种 | 参考保费/年 | 推荐理由 |",
            "|---|---|---|---|---|",
        ]
        total = 0.0
        has_total = False
        for item in items:
            budget = item.get("annual_premium_budget")
            try:
                total += float(budget)
                has_total = True
            except (TypeError, ValueError):
                pass

            reason = str(item.get("recommendation_reason") or "").replace("|", "\\|").replace("\n", " ")
            category = CATEGORY_LABELS.get(
                str(item.get("category")), str(item.get("category") or "-")
            )
            lines.append(
                f"| {item.get('priority', '-')} | {item.get('product_name') or '-'} "
                f"| {category} | ¥{_money(budget)} | {reason or '-'} |"
            )

        if has_total:
            lines += ["", f"**合计参考保费：¥{total:,.0f} / 年**"]

    return "\n".join(lines)


class ChatThreadService:

    def __init__(self, session: AsyncSession, agent: CompiledStateGraph):
        self.session = session
        self.repository = ChatThreadRepository(session)
        self.agent = agent

    async def add(self, user_id: int , title: str) -> ChatThread:
        # 用上下文管理，开启事务，运行完成，自动commit，出现异常，自动rollback
        async with self.session.begin():
            # 创建对象，对象 映射 到数据库 一条数据
            chat_thread = ChatThread(user_id = user_id, title = title)
            # 新增对象，就是插入一条数据
            await self.repository.add(chat_thread)

            return chat_thread

    async def list_by_user(self, user_id: int):
        return await self.repository.list_by_user_id(user_id)

    async def remove(self, user_id: int, id: str):
        async with self.session.begin():
            # 1.查询会话，校验会话是否属于当前用户
            chat_thread = await self.repository.required_owner(user_id, id)
            if not chat_thread:
                raise ChatThreadNotFound()
            # 2.删除会话的历史消息（State的所有的快照）
            await self.agent.checkpointer.adelete_thread(id)
            # 3.删除会话
            await self.repository.delete(chat_thread)

    async def rename(self, user_id: int , id: str, title: str):
        async with self.session.begin():
            # 1.查询会话，校验会话是否属于当前用户
            chat_thread = await self.repository.required_owner(user_id, id)
            if not chat_thread:
                # raise: 就是指扔出去一个异常，代码会立刻终止，结束运行，把异常扔给调用者
                raise ChatThreadNotFound()
            # 2.修改标题
            chat_thread.title = title
            # 3.刷新数据
            await self.session.flush()
            await self.session.refresh(chat_thread)
            # 4.返回
            return chat_thread

    async def get_chat_history(self, user_id: int, thread_id: str):
        # 1.校验当前会话是否属于当前用户
        chat_thread = await self.repository.required_owner(user_id, thread_id)
        if not chat_thread:
            # raise: 就是指扔出去一个异常，代码会立刻终止，结束运行，把异常扔给调用者
            raise ChatThreadNotFound()
        # 2.查询会话历史
        config = {"configurable": {"thread_id": thread_id}}
        state_snapshot = await self.agent.aget_state(config)
        additional_infos = state_snapshot.values.get("additional_info") or {}


        # 3.封装历史消息
        messages = []
        pending_sources: dict = {}

        for message in state_snapshot.values.get('messages', []):
            # 3.0.条款检索的工具消息：旧会话没有保存 additional_info 时，用它兜底回填
            if isinstance(message, ToolMessage) and message.name == "retrieve_insurance_clause":
                try:
                    data = json.loads(message.content) if isinstance(message.content, str) else message.content
                except Exception:
                    data = {}
                if isinstance(data, dict):
                    pending_sources.update(data)
                continue

            # 3.1.保存方案的工具消息出现的位置，就是用户确认的位置
            if isinstance(message, ToolMessage) and message.name == "save_insurance_plan":
                data = {}
                if isinstance(message.content, str):
                    try:
                        data = json.loads(message.content)
                    except Exception:
                        data = {}
                elif isinstance(message.content, dict):
                    data = message.content

                decision = data.get("user_decision")
                # 兼容旧数据：没有 user_decision 时按 plan_id / 提示语判断
                if not decision:
                    raw_message = str(data.get("message", ""))
                    if data.get("plan_id"):
                        decision = {"action": "approve"}
                    elif "取消" in raw_message:
                        reason = raw_message.split("原因:", 1)[1].strip() if "原因:" in raw_message else ""
                        decision = {"action": "reject", "reject_reason": reason}

                if decision:
                    messages.append(ChatMessageResponse(role="assistant", content=CONFIRM_QUESTION))
                    if decision.get("action") == "approve":
                        messages.append(ChatMessageResponse(role="user", content="确认保存保险方案"))
                    else:
                        reason = decision.get("reject_reason") or ""
                        content = f"取消保存保险方案：{reason}" if reason else "取消保存保险方案"
                        messages.append(ChatMessageResponse(role="user", content=content))
                continue  # ToolMessage 本身不展示

            # 3.2.用户消息
            if isinstance(message, HumanMessage):
                if message.text:
                    messages.append(ChatMessageResponse(role="user", content=message.text))
                continue

            # 3.3.AI消息：如果带了 save_insurance_plan 调用，把方案预览合并进来
            if isinstance(message, AIMessage):
                content = message.text or ""

                for call in (message.tool_calls or []):
                    if call.get("name") != "save_insurance_plan":
                        continue

                    args = call.get("args") or {}
                    if isinstance(args, str):
                        try:
                            args = json.loads(args)
                        except Exception:
                            args = {}

                    preview = format_plan_preview(args.get("plan") or {})
                    # 模型已经在正文里写过方案表格时不重复渲染
                    if preview and "|---" not in content:
                        content = f"{content}\n\n{preview}" if content else preview

                if content:
                    info = additional_infos.get(message.id)
                    # 兼容旧会话：从工具消息里回填引用信息
                    if pending_sources and re.search(r"\[ref-[^\]]+\]", content):
                        if not info:
                            info = dict(pending_sources)
                        pending_sources.clear()
                    messages.append(
                        ChatMessageResponse(
                            role="assistant",
                            content=content,
                            additional_info=info,
                        ))

        interrupt_value = (
            state_snapshot.interrupts[0].value
            if getattr(state_snapshot,"interrupts", None)
            else None
        )

        return ChatHistoryResponse(
            thread_id = thread_id,
            messages = messages,
            interrupt = interrupt_value,
        )
