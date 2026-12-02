from aiogram import Router, types
from aiogram.filters import Command
from core.database.models import User
from core.i18n import i18n
from bots.telegram.filters.permission import HasPermission

router = Router(name="faq")


@router.message(Command("faq"), HasPermission("cmd.faq"))
async def cmd_faq(message: types.Message, db_user: User):
    title = i18n.get("faq.title", lang=db_user.lang)
    q1 = i18n.get("faq.items.how_it_works", lang=db_user.lang)
    q2 = i18n.get("faq.items.support", lang=db_user.lang)

    await message.answer(f"{title}\n\n• {q1}\n• {q2}")
