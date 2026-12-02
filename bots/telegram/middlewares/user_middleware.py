from typing import Callable, Dict, Any, Awaitable
from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, User as TgUser
from core.services.user_service import user_service
from core.i18n import i18n

class UserMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any]
    ) -> Any:
        tg_user: TgUser | None = data.get("event_from_user")
        if tg_user and not tg_user.is_bot:
            db_user = await user_service.get_or_create(
                platform="tg",
                external_id=tg_user.id,
                username=tg_user.username,
                default_lang=tg_user.language_code or "ru"
            )
            if db_user.is_banned:
                if hasattr(event, "answer"):
                    await event.answer(i18n.get("common.banned", lang=db_user.lang))
                return
            data["db_user"] = db_user

        return await handler(event, data)
