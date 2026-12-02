import asyncio
from config import settings
from bots.telegram.bot import tg_runner
from bots.discord.bot import discord_runner

class BotManager:
    def __init__(self):
        self.tg_task: asyncio.Task | None = None
        self.discord_task: asyncio.Task | None = None
        # Флаги автозапуска инициализируются из конфига, но могут меняться в рантайме
        self.autostart_tg: bool = settings.web.autostart_tg
        self.autostart_discord: bool = settings.web.autostart_discord

    @property
    def is_tg_running(self) -> bool:
        return self.tg_task is not None and not self.tg_task.done()

    @property
    def is_discord_running(self) -> bool:
        return self.discord_task is not None and not self.discord_task.done()

    async def start_autostart_bots(self):
        if self.autostart_tg:
            await self.start_tg()
        if self.autostart_discord:
            await self.start_discord()

    async def start_tg(self):
        if not self.is_tg_running:
            self.tg_task = asyncio.create_task(tg_runner.start())

    async def stop_tg(self):
        if self.is_tg_running:
            await tg_runner.stop()
            self.tg_task.cancel()
            self.tg_task = None

    async def start_discord(self):
        if not self.is_discord_running:
            self.discord_task = asyncio.create_task(discord_runner.start())

    async def stop_discord(self):
        if self.is_discord_running:
            await discord_runner.stop()
            self.discord_task.cancel()
            self.discord_task = None

    async def stop_all(self):
        await self.stop_tg()
        await self.stop_discord()

bot_manager = BotManager()
