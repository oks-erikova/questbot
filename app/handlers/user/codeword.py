from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

from app.config import settings

from app.services.users import UsersService
from app.services.game_logic import GameLogicService
from app.models.user_model import UserModel

router = Router()
users_service = UsersService()
game_logic_service = GameLogicService()

#обработка команды /codeword
@router.message(Command("codeword"))
async def cmd_codeword(message: Message, user: UserModel):
    # предлагаем ввести кодовое слово
    codeword_point_code = settings.codeword_point_code
    result = await game_logic_service.handle_text(user, codeword_point_code)
    if result["type"] == "suggest_game":
        kb = InlineKeyboardMarkup(
            inline_keyboard=[
                 [
                    InlineKeyboardButton(
                      text="Ввести кодовое слово",
                      callback_data=f"play_the_game:{result["point_id"]}"
                       )
                   ]
               ]
           )
        await message.answer("Ты готов ввести кодовое слово? Нажми кнопку и вводи! Помни, что количество попыток ограничено!",
                             reply_markup=kb)
        return
    await message.answer(result["text"])
