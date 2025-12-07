from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

from app.services.users import UsersService
from app.models.user_model import UserModel

router = Router()
users_service = UsersService()

#обработка команды /results
@router.message(Command("results"))
async def cmd_change_nick(message: Message, user: UserModel):    
        
    #выдадим ответ и статус еще вывести
    await message.answer("Скоро я научусь показывать результаты")


    

