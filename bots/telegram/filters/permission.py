from aiogram.filters import BaseFilter
from aiogram.types import TelegramObject
from core.services.access_service import access_service
from core.i18n import i18n

class HasPermission(BaseFilter):
    def __init__(self, feature_key: str):
        self.feature_key = feature_key

    async def __call__(self, event: TelegramObject, db_user=None) -> bool:
        if not db_user:
            return False
        allowed = await access_service.has_permission(db_user.id, self.feature_key)
        if not allowed and hasattr(event, "answer"):
            await event.answer(i18n.get("common.no_permission", lang=db_user.lang))
        return allowed
