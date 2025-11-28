from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import (
    Message,
    CallbackQuery,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
)

from app.services.users import UsersService

router = Router()
users_service = UsersService()

#команда отменить ввод ника
@router.callback_query(F.data == "cancel_set_nickname")
async def cancel_set_nick_cb(callback: CallbackQuery, db_user):

    #очистим статус у пользака
    await users_service.clear_state(db_user["user_id"])
    # уберем кнопку 
    await callback.message.edit_reply_markup(reply_markup=None)  # убрали кнопку
    # отвечаем на callback (чтобы не крутился спиннер)
    await callback.answer("Ок, смену ника отменили.")
    # дополнительное сообщение в чат
    await callback.message.answer("Ты в свободном режиме.")