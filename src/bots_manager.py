from src.bot import Bot
from src.llm_client import LLM
from src.models import GraceDecision
from src.prompts import GRACE_PROMPT
from collections import deque
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading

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

        self._lock = threading.Lock()
        self._executor = ThreadPoolExecutor(max_workers=10)

    def _update_listener_bot(self):
        """Обновляет слушателя среди активных ботов"""
        if not self.bots:
            return
        new_listener = [bot for _, bot in self.bots.items() if bot.active][0]
        new_listener.start_listening()

    def _im_crashed(self, botname):
        """Bot вызывает у BotManager, если вылетела критическая ошибка"""
        print(f"[BOTS MANAGER] Бот {botname} упал")
        self.bots[botname].stop()
        self._update_listener_bot()


    def _grace_choose_candidats(self, history) -> list[str]:
        available_bots = "\n\n".join([f"Имя: {bot.botname}\nХарактер: {bot.character}" for _, bot in self.bots.items() if bot.active])

        grace_decision: GraceDecision = self.llm.generate_with_schema(
            system_prompt=GRACE_PROMPT.format(available_bots=available_bots),
            prompt="\n".join(history),
            Schema=GraceDecision
        )

        return [bot.botname for bot in grace_decision.bots if bot.reply_rate > 0.5]
        # Еще следует добавить доп проверку, что после ответа от Grace эти боты все также active


    def _process_answers(self, history_snapshot: list[str]):
        botnames = self._grace_choose_candidats(history_snapshot)

        # 1. Запускаем все задачи параллельно и привязываем к каждой имя бота
        futures = {}
        for botname in botnames:
            bot = self.bots.get(botname)
            if bot and bot.active:
                future = self._executor.submit(
                    bot.puts_two_cents,
                    group_id=self.group_id,
                    history=history_snapshot
                )
                futures[future] = botname

        # 2. Обрабатываем результаты по мере их готовности
        for future in as_completed(futures):
            botname = futures[future]
            try:
                result = future.result()
                if result:  # на случай если _decision_maker_layer вернул None
                    message_id, answer = result
                    with self._lock:
                        self.history.append(f"\n{message_id}. [{botname}]: {answer}")
            except Exception as e:
                print(f"[BOTS MANAGER] Ошибка при ответе бота {botname}: {e}")


    def process_answering(self, new_message):
        # Пока странно, что тут сразу update history + puts cents
        # Срабатывает при каждом сообщении :/
        if new_message.chat.id != self.group_id or not new_message.text:
            return

        with self._lock:
            self.history.append(f'\n{new_message.message_id}. [{new_message.from_user.full_name}]: {new_message.text}')
            history_snapshot = self.history.copy()

        self._executor.submit(self._process_answers, history_snapshot)


    def create_bot(
            self,
            token: str,
            botname: str,
            character: str
        ):
        if botname in self.bots:
            print(f"[BOTS MANAGER] Бот {botname} уже существует")
            raise
        
        new_bot = Bot(
            token=token,
            llm=self.llm,
            botname=botname,
            character=character,
            on_error_do=self._im_crashed,
            on_listening_do=self.process_answering
        )
        new_bot.start()
        if not self.bots:
            new_bot.start_listening()

        self.bots[botname] = new_bot


    def remove_bot(self, botname: str) -> str | bool:
        self.bots[botname].stop()
        return self.bots.pop(botname, False)

    def start_bot(self, botname: str):
        self.bots[botname].start()

    def stop_bot(self, botname: str):
        was_listener = self.bots[botname].stop()
        if was_listener:
            self._update_listener_bot()

    def stop(self):
        for botname in self.bots:
            self.bots[botname].stop()

    def start(self):
        for bot in self.bots.values():
            bot.start()
        if not any(b.is_listener for b in self.bots.values()):
            self._update_listener_bot()