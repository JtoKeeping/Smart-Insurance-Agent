from uuid import UUID
from typing import Any
from pydantic import Field, BaseModel,model_validator

class ChatRequest(BaseModel):
    """基础对话请求"""

    thread_id: UUID
    message: str | None = Field(default=None,min_length=1)
    decision: dict[str, Any] | None = None

    @model_validator(mode="after")
    def check_input(self):
        if self.message is None and self.decision is None:
            raise ValueError("message 和 decision 至少提供一个")
        return self
