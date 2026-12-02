import os
import discord
from discord.ext import commands
from config import settings
from core.services.user_service import user_service
from core.services.access_service import access_service

BOT_META = {
    "name": "$bot_name",
    "token": os.getenv("$env_var", "$token"),
    "autostart": "$autostart" == "True",
}

_bot: commands.Bot | None = None


async def start():
    global _bot
    intents = discord.Intents.default()
    intents.message_content = True

    _bot = commands.Bot(
        command_prefix="!",
        intents=intents,
        proxy=settings.proxy.full_url,
    )

    @_bot.command(name="start")
    async def cmd_start(ctx: commands.Context):
        user = await user_service.get_or_create("discord", ctx.author.id, str(ctx.author))
        if not await access_service.has_permission(user.id, "cmd.start"):
            return await ctx.send("⛔ Нет доступа")
        await ctx.send("Привет! Это пользовательский бот $bot_name.")

    await _bot.start(BOT_META["token"])


async def stop():
    if _bot and not _bot.is_closed():
        await _bot.close()
