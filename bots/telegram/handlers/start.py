from aiogram import Router, types
from aiogram.filters import CommandStart, Command
from core.database.models import User
from core.i18n import i18n
from ..filters.permission import HasPermission

router = Router()


@router.message(CommandStart(), HasPermission("cmd.start"))
async def cmd_start(message: types.Message, db_user: User):
    text = i18n.get("common.welcome", lang=db_user.lang, name=message.from_user.first_name)
    await message.answer(text)


@router.message(Command("id"))
async def cmd_id(message: types.Message):
    await message.answer(
        f"ID чата: <code>{message.chat.id}</code>\n"
        f"Ваш ID: <code>{message.from_user.id}</code>",
        parse_mode="HTML",
    )
