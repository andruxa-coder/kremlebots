from src.bot import Bot

# Работает только в одной группе
# Без tools, typing_speed и прочего

class BotsManager:
    def __init__(
            self,
            llm,
            group_id: int
        ):
        self.llm = llm
        self.group_id = group_id
        self.bots: dict[str, Bot] = {}

    def _update_listener_bot(self):
        """Обновляет слушателя среди активных ботов"""
        new_listener = filter(lambda bot: bot.active, self.bots)[0]
        new_listener.start_listening()

    def _im_crashed(self, botname):
        print(f"[BOTS MANAGER] Бот {botname} упал")
        self.bots[botname].stop()
        self._update_listener_bot()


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
            group_id=self.group_id,
            llm=self.llm,
            botname=botname,
            character=character,
            on_error_do=self._im_crashed
        )
        if not self.bots:
            new_bot.start_listening()
        self.bots[botname] = new_bot


    def remove_bot(self, botname: str):
        return self.bots.pop(botname, False)

    def stop(self):
        for bot in self.bots:
            bot.stop()
            bot.stop_listening()

    def start(self):
        for bot in self.bots:
            bot.start()
        self._update_listener_bot()