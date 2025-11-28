from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

from app.services.users import UsersService


router = Router()

users_service = UsersService()

#обработка команды /changenickname
@router.message(Command("changenickname"))
async def cmd_change_nick(message: Message, db_user):
    await message.answer(
        f"Твой текущий ник: {db_user['user_nickname']}\n"
        f"Чтобы поменять — введи команду /setnickname"
    )

#обработка команды /setnickname
@router.message(Command("setnickname"))
async def cmd_set_nick(message: Message, db_user, current_game_id: int):
    await users_service.set_waiting_nickname(message.from_user.id, ttl_minutes=5)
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
        "Введи новый ник. У тебя 5 минут 🙂",
        reply_markup=cancel_kb,
    )

    #wait message.answer("Введи новый ник. У тебя 5 минут 🙂")

