from pathlib import Path
import discord
from discord.ext import commands
from config import settings
from core.services.user_service import user_service
from core.i18n import i18n


class DiscordRunner:
    def __init__(self):
        self.bot: commands.Bot | None = None

    async def start(self):
        intents = discord.Intents.default()
        intents.message_content = True

        self.bot = commands.Bot(
            command_prefix="!",
            intents=intents,
            proxy=settings.proxy.full_url,
        )

        @self.bot.check
        async def global_ban_check(ctx: commands.Context) -> bool:
            user = await user_service.get_or_create(
                platform="discord",
                external_id=ctx.author.id,
                username=str(ctx.author),
            )
            if user.is_banned:
                await ctx.send(i18n.get("common.banned", lang=user.lang))
                return False
            return True

        cogs_dir = Path("bots/discord/cogs")
        for file in cogs_dir.glob("*.py"):
            if not file.name.startswith("_"):
                await self.bot.load_extension(f"bots.discord.cogs.{file.stem}")

        await self.bot.start(settings.api.discord_bot_token)

    async def stop(self):
        if self.bot and not self.bot.is_closed():
            await self.bot.close()


discord_runner = DiscordRunner()
