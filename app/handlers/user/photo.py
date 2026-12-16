from aiogram import Router, F
from aiogram.types import Message

from app.constants.states import States as S
from app.models.user_model import UserModel
from app.services.game_logic import GameLogicService

router = Router()
game_logic_service = GameLogicService()

# если прислали картинку
@router.message(F.photo)
async def photo_input(message: Message, user: UserModel):    
    #временная заглушка
    await message.answer("Вы прислали неправильный запрос, следуйте правилам игры")
    return
    result = await game_logic_service.handle_photo(user, message.photo[-1].file_id)
    await message.answer(result["text"])
    