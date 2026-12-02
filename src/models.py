from pydantic import BaseModel, Field

class GraceOneBotModel(BaseModel):
    botname: str
    emoji: str = ""
    reasoning: str = ""
    reply_rate: float = Field(ge=0, le=1)

class AnswerModel(BaseModel):
    message_id: int
    answer: str