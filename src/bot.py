from telebot import TeleBot
import threading
from src.llm_client import LLM
from src.models import AnswerModel
from src.prompts import ANSWER_PROMPT

class Bot:
    def __init__(
            self,
            token: str,
            llm: LLM,
            botname: str,
            character: str,
            on_error_do,
            on_listening_do
        ):
        self.token = token
        self.llm = llm
        self.botname = botname
        self.character = character
        self.on_error_do = on_error_do
        self.on_listening_do = on_listening_do

        self.bot = TeleBot(token=self.token)
        self.active: bool = False
        self.is_listener: bool = False

        self._poll_thread: threading.Thread | None = None


    def start(self):
        self.active = True

    def stop(self) -> bool:
        was_listener = self.stop_listening()
        self.active = False
        return was_listener


    def _run_polling(self):
        try:
            self.bot.infinity_polling(timeout=20, long_polling_timeout=20)
        except Exception as error:
            if self.is_listener:
                self.is_listener = False
                self.on_error_do(self.botname)

    def start_listening(self):
        if self.is_listener or not self.bot:
            return
        self.bot.register_message_handler(self.on_listening_do)
        self.is_listener = True

        self._poll_thread = threading.Thread(target=self._run_polling, daemon=True)
        self._poll_thread.start()
        print(self.botname + ": Я слушатель!")

    def stop_listening(self) -> bool:
        was_listener = self.is_listener
        self.is_listener = False
        if self.bot:
            self.bot.stop_polling()
        if self._poll_thread and self._poll_thread.is_alive():
            self._poll_thread.join(timeout=25)
        return was_listener


    def _decision_maker_layer(self):
        return True

    def puts_two_cents(self, group_id: int, history: list[str]) -> tuple[int, str]:
        if not self._decision_maker_layer():
            return

        self.bot.send_chat_action(group_id, 'typing')
        
        data: AnswerModel = self.llm.generate_with_schema(
            system_prompt=ANSWER_PROMPT.format(
                botname=self.botname,
                character=self.character
            ),
            prompt="\n".join(history),
            Schema=AnswerModel
        )

        self_message = self.bot.send_message(
            chat_id=group_id,
            text=data.answer,
            reply_to_message_id=data.message_id,
            allow_sending_without_reply=True,
            #parse_mode='Markdown'
        )
        return self_message.message_id, data.answer
