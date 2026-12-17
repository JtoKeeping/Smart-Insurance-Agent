from fastapi.sse import ServerSentEvent
from collections.abc import AsyncIterator
from langchain.messages import HumanMessage
from langchain_core.messages import AIMessage
from langgraph.graph.state import CompiledStateGraph
from sqlalchemy.ext.asyncio import AsyncSession
from langgraph.stream import CustomTransformer
from app.modules.chat_thread.repository import ChatThreadRepository
from app.modules.chat_thread.exceptions import ChatThreadNotFound
from .schema import ChatRequest
from ...agents.schemas import InsuranceAgentContext
from langgraph.types import Command
from app.agents.schemas import AdditionalInfo



class ChatService:

    def __init__(self, session: AsyncSession, agent: CompiledStateGraph):
        self.agent = agent
        self.repository = ChatThreadRepository(session)

    async def chat_stream(
        self,
        user_id: int,
        request: ChatRequest
    ) -> AsyncIterator[ServerSentEvent]:
        """实现Agent流式对话的函数"""

        # 1.校验，判断当前thread_id是否属于当前用户
        chat_thread = await self.repository.required_owner(user_id, request.thread_id)
        if not chat_thread:
            # 指定会话不属于当前用户
            raise ChatThreadNotFound()

        # 1.准备输入：新消息 or 恢复中断
        if request.decision:
            _input = Command(resume=request.decision)
        else:
            _input = {"messages": [HumanMessage(request.message)]}


        # 3.组织config，实现会话记忆
        config = {"configurable": {"thread_id": str(request.thread_id)}}

        context = InsuranceAgentContext(user_id=user_id)

        # 4.调用Agent,使用v3协议获取异步事件流
        stream = await self.agent.astream_events(
            _input,
            config,
            context=context,
            version="v3",
            transformers=[CustomTransformer],
        )

        # 记录AIMessage的ID和引用信息
        final_message_id: str | None = None
        additional_info: AdditionalInfo = {}


        # 5.处理流式事件：文本增量、引用信息、中断
        async for event in stream:
            method = event['method']

            if method == 'messages':
                data = event['params']['data'][0]
                if isinstance(data, AIMessage):
                    if data.text:
                        yield ServerSentEvent(data=data.text, event="message")
                elif isinstance(data, dict):
                    if data.get('event') == 'message-start' and data.get('id'):
                        final_message_id = data.get('id')
                    delta = data.get('delta') or {}
                    if delta.get('text'):
                        yield ServerSentEvent(data=delta['text'], event="message")

            if method == 'custom':
                data = event['params']['data']
                if isinstance(data, dict) and data.get('type') == 'additional_info':
                    additional_info = data.get('data', {})
                    yield ServerSentEvent(data=data.get('data'), event="additional_info")


        interrupts = await stream.interrupts()
        for item in interrupts:
            yield ServerSentEvent(data=item.value, event="interrupt")

        if final_message_id and additional_info:
            await self.agent.aupdate_state(
                config,
                {'additional_info': {final_message_id: additional_info}}
            )



        yield ServerSentEvent(data="END", event="done")
