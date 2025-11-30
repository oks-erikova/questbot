from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import (
    Message,
    CallbackQuery,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
)

from app.services.users import UsersService
from app.models.user_model import UserModel
from app.constants.states import States as S

router = Router()
users_service = UsersService()

#команда отменить ввод ника
@router.callback_query(F.data == "cancel_set_nickname")
async def cancel_set_nick_cb(callback: CallbackQuery, user: UserModel):
    # проверим, что пользователь реально в статусе ожидание ника
    if user.user_state == S.USER_WAITING_NICKNAME:
        # очистим статус у пользака
        await users_service.clear_state(user.user_id, user.current_game_id)
        # дополнительное сообщение в чат
        await callback.message.answer("Ты в свободном режиме.")
    else:
        await callback.message.answer("Ожидание нового ника уже закончилось, чтобы сменить ник, воспользуйся меню.")
    # уберем кнопку 
    await callback.message.edit_reply_markup(reply_markup=None)  # убрали кнопку
    # отвечаем на callback (чтобы не крутился спиннер)
    await callback.answer("Ок, смену ника отменили.")
    