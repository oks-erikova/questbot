from aiogram import Router, F
from aiogram.types import Message
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

from app.services.users import UsersService
from app.services.game_logic import GameLogicService
from app.constants.states import States as S
from app.services.game import GameService
from app.models.user_model import UserModel
from app.utils import pluralize
from app.constants.points_types import PointsTypes as PT

router = Router()
users_service = UsersService()
game_logic_service = GameLogicService()
game_service = GameService()
from aiogram.filters import StateFilter

from loguru import logger

#ввод любого текста в чат
@router.message(StateFilter(None),F.text & ~F.text.startswith("/"))
async def any_text(message: Message, user: UserModel):
    #временная заглушка
    await message.answer("Вы прислали неправильный запрос, следуйте правилам игры")
    return
    result = await game_logic_service.handle_text(user, message.text.strip())
    #проверим результат, если там надо показать окошко с кнопками, то показываем его    
    # с предложением сыграть в игру
    if result["type"] == "suggest_game":
        kb = InlineKeyboardMarkup(
            inline_keyboard=[
                 [
                    InlineKeyboardButton(
                      text="Играть",
                      callback_data=f"play_the_game:{result['point_id']}"
                       )
                   ]
               ]
           )
        await message.answer(result["text"],
                        reply_markup=kb, 
                        parse_mode="HTML")    
        return
    
    if result["message_answer_url"]:
            await message.answer_photo(result["message_answer_url"])
    await message.answer(result["text"], parse_mode="HTML")
