from pydantic import BaseModel, Field

class GraceOneBotModel(BaseModel):
    botname: str
    emoji: str = ""
    reasoning: str = ""
    reply_rate: float = Field(ge=0, le=1)

class GraceDecision(BaseModel):
    bots: list[GraceOneBotModel]


class AnswerModel(BaseModel):
    message_id: int
    answer: str