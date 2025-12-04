from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

from app.services.users import UsersService
from app.models.user_model import UserModel

router = Router()
users_service = UsersService()

#обработка команды /codeword
@router.message(Command("codeword"))
async def cmd_codeword(message: Message, user: UserModel):
    await message.answer("Тут будем проверять кодовое слово")
