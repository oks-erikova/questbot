from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

from app.services.game_logic import GameLogicService
from app.models.user_model import UserModel

router = Router()
game_logic_service = GameLogicService()

#обработка команды /results
@router.message(Command("results"))
async def cmd_resultsk(message: Message, user: UserModel):    
    res = await   game_logic_service.handle_results(user)
    #выдадим ответ и статус еще вывести
    await message.answer(res, parse_mode="HTML")


    

