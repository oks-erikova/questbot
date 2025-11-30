from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

from app.services.users import UsersService
from app.models.user_model import UserModel

router = Router()
users_service = UsersService()

#обработка команды /changenickname
@router.message(Command("changenickname"))
async def cmd_change_nick(message: Message, user: UserModel):
    await message.answer(
        f"Твой текущий ник: {user.user_nickname}\n"
        f"Чтобы поменять — введи команду /setnickname"
    )

#обработка команды /setnickname
@router.message(Command("setnickname"))
async def cmd_set_nick(message: Message, user: UserModel):
    await users_service.set_waiting_nickname(user.user_id,user.current_game_id)
    #создадим кнопку
    cancel_kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(
                text="Отменить ввод", 
                callback_data="cancel_set_nickname"
                )
            ]
        ]
    )
    #выдадим ответ
    await message.answer(
        "Введи новый ник 🙂",
        reply_markup=cancel_kb,
    )

    

