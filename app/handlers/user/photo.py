from aiogram import Router, F
from aiogram.types import Message
from app.services.points import PointsService
from app.constants.states import States as S

router = Router()
points_service = PointsService()

# если прислали картинку
@router.message(F.photo)
async def photo_input(message: Message, db_user):
    # если у него статус не ожидание фото, то просто отвечаем
    if db_user["user_state"] != S.USER_WAITING_PHOTO:
        await message.answer("Фото сейчас не требуется.")
        return
    # если ожидаем фото, то вызываем нужный метод
    result = await points_service.handle_photo(db_user, message.photo[-1].file_id)
    await message.answer(result["text"])