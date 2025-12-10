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
        logger.info(result["is_taken"])
        if result["is_taken"] == "False":
            await message.answer(result["text"])
        word_attemts = pluralize.pluralize(result["max_attempts"], "попытка", "попытки", "попыток")
        word_ttl = pluralize.pluralize(result["wait_ttl"], "минута", "минуты", "минут")
        if result["point_type"] == PT.POINT_TYPE_PHOTO:
            await message.answer(f"Ура, тебе доступна новая игра!!\n"
                                f"Сыграй со мной и получи дополнительный балл за правильно выполненное задание или верный ответ!\n"                                
                                f"На ответ дается {result["wait_ttl"]} {word_ttl}/ \n"
                                f"Если не успеешь, можешь вернуться к игре позже, просто введи еще раз код этой точки!",
                                reply_markup=kb)
        else:
            await message.answer(f"Ура, тебе доступна новая игра!!\n"
                        f"Сыграй со мной и получи дополнительный балл за правильно выполненное задание или верный ответ!\n"
                        f"У тебя будет {result["max_attempts"]} {word_attemts} ввести правильный ответ!\n"
                        f"На ответ дается {result["wait_ttl"]} {word_ttl}, будь внимателен, иначе попытка сгорит!\n"
                        f"Если попытки останутся, можешь вернуться к игре позже, просто введи еще раз код этой точки!",
                        reply_markup=kb)    
        return
    await message.answer(result["text"])
