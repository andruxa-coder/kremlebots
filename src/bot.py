from telebot import TeleBot
from src.llm_client import LLM
from src.models import AnswerModel
from src.promts import ANSWER_PROMPT

class Bot:
    def __init__(
            self,
            token: str,
            group_id: int,
            llm: LLM,
            botname: str,
            character: str,
            on_error_do: function,
            on_listening_do: function
        ):
        self.token = token
        self.group_id = group_id
        self.llm = llm
        self.botname = botname
        self.character = character

        self.on_error_do = on_error_do
        self.on_listening_do = on_listening_do

        self.bot = None
        self.active = False
        self.is_listener = False

        self.bot.register_message_handler(self.handle, func=lambda m: True)


    def start(self):
        self.bot = TeleBot(token=self.token)
        self.active = True

    def stop(self):
        self.stop_listening()
        self.active = False
        self.bot = None


    def _listener_handler(self, message):
        try:
            self.on_listening_do()
        except:
            self.on_error_do(self.botname)

    def start_listening(self):
        self.bot.register_message_handler(self._listener_handle, func=lambda m: True)
        self.is_listener = True

    def stop_listening(self):
        self.bot.stop_polling()
        try:
            return self.is_listener
        finally:
            self.is_listener = False


    def _decision_maker_layer(self):
        return True

    def puts_two_cents(self, group_id: int, history: str):
        if not self._decision_maker_layer():
            return
        
        data = self.llm.generate_with_schema(
            system_prompt=ANSWER_PROMPT.format(
                botname=self.botname,
                character=self.character
            ),
            prompt=history,
            Schema=AnswerModel
        )

        self.bot.reply_to(
            message=data.message_id,
            chat_id=group_id,
            text=data.answer,
            parse_mode='markdown'
        )
