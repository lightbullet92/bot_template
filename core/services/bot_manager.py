import asyncio
from config import settings
from bots.telegram.bot import tg_runner
from bots.discord.bot import discord_runner


class BotManager:
    def __init__(self):
        self.tg_task: asyncio.Task | None = None
        self.discord_task: asyncio.Task | None = None
        self.autostart_tg: bool = settings.web.autostart_tg
        self.autostart_discord: bool = settings.web.autostart_discord

    @property
    def is_tg_running(self) -> bool:
        return self.tg_task is not None and not self.tg_task.done()

    @property
    def is_discord_running(self) -> bool:
        return self.discord_task is not None and not self.discord_task.done()

    async def start_tg(self):
        if not self.is_tg_running:
            self.tg_task = asyncio.create_task(tg_runner.start())

    async def stop_tg(self):
        if self.is_tg_running:
            try:
                await asyncio.wait_for(tg_runner.stop(), timeout=2.0)
            except asyncio.TimeoutError:
                pass
            finally:
                if self.tg_task:
                    self.tg_task.cancel()
                    self.tg_task = None

    async def start_discord(self):
        if not self.is_discord_running:
            self.discord_task = asyncio.create_task(discord_runner.start())

    async def stop_discord(self):
        if self.is_discord_running:
            try:
                await asyncio.wait_for(discord_runner.stop(), timeout=2.0)
            except asyncio.TimeoutError:
                pass
            finally:
                if self.discord_task:
                    self.discord_task.cancel()
                    self.discord_task = None

    async def start_autostart_bots(self):
        if self.autostart_tg:
            await self.start_tg()
        if self.autostart_discord:
            await self.start_discord()

    async def stop_all(self):
        await asyncio.gather(self.stop_tg(), self.stop_discord(), return_exceptions=True)


bot_manager = BotManager()
