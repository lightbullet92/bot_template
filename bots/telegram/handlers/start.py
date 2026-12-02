from aiogram import Router, types
from aiogram.filters import CommandStart
from core.database.models import User
from core.i18n import i18n

router = Router(name="start")

@router.message(CommandStart())
async def cmd_start(message: types.Message, db_user: User):
    text = i18n.get("common.welcome", lang=db_user.lang, name=message.from_user.first_name)
    await message.answer(text)
