import asyncio
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType

SOURCES_DIR = Path("sources/bots")
TEMPLATES_DIR = Path("core/templates")

PLATFORM_TEMPLATES: dict[str, str] = {
    "telegram": "tg_bot.py.tpl",
    "discord": "discord_bot.py.tpl",
}


@dataclass
class CustomBotEntry:
    bot_id: str                 # Уникальный ключ: "User/telegram/mybot"
    owner: str                  # Подпапка владельца: "User"
    platform: str               # "telegram" или "discord"
    file_name: str              # "mybot.py"
    name: str                   # Имя из BOT_META["name"]
    autostart: bool             # Флаг из BOT_META["autostart"]
    module: ModuleType | None   # None, если при загрузке файла произошла ошибка
    task: asyncio.Task | None = None
    last_error: str | None = None

    @property
    def is_running(self) -> bool:
        return self.task is not None and not self.task.done()
