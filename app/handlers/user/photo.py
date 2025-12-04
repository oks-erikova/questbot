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
    # если у него статус не ожидание фото, то просто отвечаем
    if user.user_state != S.USER_WAITING_PHOTO:
        await message.answer("Фото сейчас не требуется.")
        return
    # если ожидаем фото, то вызываем нужный метод
    result = await game_logic_service.handle_photo(user, message.photo[-1].file_id)
    await message.answer(result["text"])
    # пока логика не описана просто вернем текст 
    #await message.answer("Скоро мы сможем получать фотку")