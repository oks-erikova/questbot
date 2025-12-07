from aiogram import Router, F
from aiogram.types import Message
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

from app.services.users import UsersService
from app.services.game_logic import GameLogicService
from app.constants.states import States as S
from app.services.game import GameService
from app.models.user_model import UserModel
from app.constants import messages

router = Router()
users_service = UsersService()
game_logic_service = GameLogicService()
game_service = GameService()

from loguru import logger

#ввод любого текста в чат
@router.message(F.text)
async def any_text(message: Message, user: UserModel):
    result = await game_logic_service.handle_text(user, message.text.strip())
    #проверим результат, если там надо показать окошко с кнопками, то показываем его    
    # с предложением сыграть в игру
    if result["type"] == "suggest_game":
        kb = InlineKeyboardMarkup(
            inline_keyboard=[
                 [
                    InlineKeyboardButton(
                      text="Играть",
                      callback_data=f"play_the_game:{result["point_id"]}"
                       )
                   ]
               ]
           )
        await message.answer("Ура, тебе доступна новая игра!!\n"
                            "Сыграй со мной и получи дополнительный балл за правильно выполненное задание или верный ответ!\n"
                            "Если хочешь, можешь вернуться к игре позже, просто введи еще раз код этой точки!",
                             reply_markup=kb)
        return
    await message.answer(result["text"])
