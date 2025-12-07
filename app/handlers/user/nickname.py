from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

from app.services.users import UsersService
from app.models.user_model import UserModel

from app.constants import messages

router = Router()
users_service = UsersService()

#обработка команды /changenickname
@router.message(Command("changenickname"))
async def cmd_change_nick(message: Message, user: UserModel):    
    #создадим кнопку
    set_nickname_kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(
                text= "Сменить ник", 
                callback_data="set_nickname"
                )
            ]
        ]
    )
    #выдадим ответ
    await message.answer(
        "Чтобы сменить ник, нажми на кнопку 🙂",
        reply_markup=set_nickname_kb,
    )


    

