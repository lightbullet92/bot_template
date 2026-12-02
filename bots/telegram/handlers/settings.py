from aiogram import Router, types, F
from aiogram.filters import Command
from aiogram.utils.keyboard import InlineKeyboardBuilder
from core.database.models import User
from core.services.user_service import user_service
from core.i18n import i18n

router = Router(name="settings")

@router.message(Command("lang"))
async def cmd_lang(message: types.Message, db_user: User):
    kb = InlineKeyboardBuilder()
    kb.button(text="🇷🇺 Русский", callback_data="set_lang:ru")
    kb.button(text="🇬🇧 English", callback_data="set_lang:en")
    await message.answer(
        i18n.get("common.choose_lang", lang=db_user.lang),
        reply_markup=kb.as_markup()
    )

@router.callback_query(F.data.startswith("set_lang:"))
async def cb_set_lang(callback: types.CallbackQuery):
    new_lang = callback.data.split(":")[1]
    await user_service.set_language("tg", callback.from_user.id, new_lang)
    await callback.message.edit_text(i18n.get("common.lang_changed", lang=new_lang))
    await callback.answer()
