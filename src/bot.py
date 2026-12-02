from src.promts import ANSWER_PROMPT, GRACE_PROMPT

class Bot:
    def __init__(
            self,
            token: str,
            group_id: int,
            llm,
            botname: str,
            character: str,
            on_error_do: function
        ):
        self.token = token
        self.group_id = group_id
        self.llm = llm
        self.botname = botname
        self.character = character
        self.on_error_do = on_error_do
