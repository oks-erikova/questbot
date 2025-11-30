from aiogram import Router, F
from aiogram.types import Message

router = Router()

# Ловим всё, что НЕ текст и НЕ фото
@router.message(~F.text & ~F.photo)
async def wrong_format(message: Message):
    await message.answer("Вы прислали неправильный запрос, следуйте правилам игры")