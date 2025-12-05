from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

from app.config import settings

from app.services.users import UsersService
from app.models.user_model import UserModel

router = Router()
users_service = UsersService()

#обработка команды /codeword
@router.message(Command("codeword"))
async def cmd_codeword(message: Message, user: UserModel):
    await message.answer("Тут будем проверять кодовое слово")
    
    # Вы готовы ввести кодовое слово? 
    # надо проверить статус
    
    # если да, то переводим в режим ожидания кодового слова   
    codeword_point_id = settings.codeword_point_id
    #создадим кнопку
    input_codeword_kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(
                text="Ввесли кодовое слово", 
                callback_data=f"play_the_game:{codeword_point_id}"
                )
            ]
        ]
    )
    #выдадим ответ
    await message.answer(
        "Ты уверен, что хочешь ввевсти кодовое слово? 🙂",
        reply_markup=input_codeword_kb,
    )