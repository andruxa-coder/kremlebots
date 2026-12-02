from src.bot import Bot
from src.llm_client import LLM
from src.models import GraceOneBotModel
from src.promts import GRACE_PROMPT
from collections import deque

# Работает только в одной группе
# Без tools, typing_speed и прочего

class BotsManager:
    def __init__(
            self,
            llm: LLM,
            group_id: int
        ):
        self.llm = llm
        self.group_id = group_id
        self.bots: dict[str, Bot] = {}
        self.history = deque(maxlen=10)

    def _update_listener_bot(self):
        """Обновляет слушателя среди активных ботов"""
        new_listener = filter(lambda bot: bot.active, self.bots)[0]
        new_listener.start_listening()

    def _im_crashed(self, botname):
        """Bot вызывает у BotManager, если вылетела критическая ошибка"""
        print(f"[BOTS MANAGER] Бот {botname} упал")
        self.bots[botname].stop()
        self._update_listener_bot()


    def _grace_choose_candidats(self):
        available_bots = "\n\n".join([f"Имя: {bot.botname}\nХарактер: {bot.character}" for bot in self.bots if bot.active])

        grace_decision: list[GraceOneBotModel] = self.llm.generate_with_schema(
            system_prompt=GRACE_PROMPT.format(available_bots=available_bots),
            prompt="\n".join(self.history),
            Schema=list[GraceOneBotModel]
        )

        return [data.botname for data in grace_decision if data.reply_rate > 0.5]

    def ping_bots(self, new_message):
        # Пока странно, что тут сразу update history + puts cents
        # Срабатывает при каждом сообщении :/
        # Видит только text_messages
        sender = f"{new_message.from_user.first_name} {new_message.from_user.last_name}".strip()
        self.history.append(f'\n{new_message.message_id}. [{sender}]: {new_message.text}')

        botnames = self._grace_choose_candidats()
        for botname in botnames:
            self.bots[botname].puts_two_cents(group_id=self.group_id, history=self.history)


    def create_bot(
            self,
            token: str,
            botname: str,
            character: str
        ):
        if botname in self.bots:
            raise f"Бот {botname} уже существует"
        
        new_bot = Bot(
            token=token,
            llm=self.llm,
            botname=botname,
            character=character,
            on_error_do=self._im_crashed,
            on_listening_do=self.ping_bots
        )
        if not self.bots:
            new_bot.start_listening()
        new_bot.start()

        self.bots[botname] = new_bot


    def remove_bot(self, botname: str):
        return self.bots.pop(botname, False)

    def start_bot(self, botname: str):
        self.bots[botname].start()

    def stop_bot(self, botname: str):
        was_listener = self.bots[botname].stop()
        if was_listener:
            self._update_listener_bot()

    def stop(self):
        for bot in self.bots:
            bot.stop()

    def start(self):
        for bot in self.bots:
            bot.start()
        self._update_listener_bot()