import os
from aiogram import Bot, Dispatcher, types
from aiogram.filters import CommandStart
from aiogram.client.session.aiohttp import AiohttpSession
from config import settings
from core.services.user_service import user_service
from core.services.access_service import access_service

BOT_META = {
    "name": "$bot_name",
    "token": os.getenv("$env_var", "$token"),
    "autostart": "$autostart" == "True",
}

dp = Dispatcher()
_bot: Bot | None = None


@dp.message(CommandStart())
async def cmd_start(message: types.Message):
    user = await user_service.get_or_create("tg", message.from_user.id, message.from_user.username)
    if not await access_service.has_permission(user.id, "cmd.start"):
        return await message.answer("⛔ Нет доступа")
    await message.answer("Привет! Это пользовательский бот $bot_name.")


async def start():
    global _bot
    session = AiohttpSession(proxy=settings.proxy.full_url)
    _bot = Bot(token=BOT_META["token"], session=session)
    await dp.start_polling(_bot)


async def stop():
    if _bot:
        await dp.stop_polling()
        await _bot.session.close()
