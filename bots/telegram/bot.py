from aiogram import Bot, Dispatcher
from aiogram.client.session.aiohttp import AiohttpSession
from config import settings
from .handlers import get_main_router
from .middlewares.user_middleware import UserMiddleware


class TelegramRunner:
    def __init__(self):
        self.bot: Bot | None = None
        self.dp = Dispatcher()
        self.dp.update.middleware(UserMiddleware())
        self.dp.include_router(get_main_router())

    async def start(self):
        session = AiohttpSession(proxy=settings.proxy.full_url)
        self.bot = Bot(token=settings.api.tg_bot_token, session=session)
        await self.dp.start_polling(self.bot)

    async def stop(self):
        if self.bot:
            await self.dp.stop_polling()
            await self.bot.session.close()


tg_runner = TelegramRunner()
