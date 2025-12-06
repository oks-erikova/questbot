from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

from app.config import settings

from app.services.users import UsersService
from app.models.user_model import UserModel

from app.constants import messages

router = Router()
users_service = UsersService()

#обработка команды /codeword
@router.message(Command("codeword"))
async def cmd_codeword(message: Message, user: UserModel):
    # предлагаем ввести кодовое слово
    codeword_point_id = settings.codeword_point_id
    #создадим кнопку
    input_codeword_kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(
                text=messages.INLINE_INPUT_CODEWORD,
                callback_data=f"play_the_game:{codeword_point_id}"
                )
            ]
        ]
    )
    #выдадим ответ
    await message.answer(
        messages.MESSAGE_INPUT_CODEWORD,
        reply_markup=input_codeword_kb,
    )