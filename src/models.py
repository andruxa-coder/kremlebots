from pydantic import BaseModel, Field

class GraceBot(BaseModel):
    botname: str
    reply_rate: float = Field(ge=0, le=1)
    emoji: str = ""
    reasoning: str = ""