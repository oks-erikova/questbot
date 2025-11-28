from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.types import Message

from app.services.game_settings import GameSettingsService
from app.services.game import GameService
from app.services.users import UsersService
from app.constants.game_settings_keys import GameSettingKey as K
from app.constants.images_url import WELCOME_IMAGE_URL

router = Router()

settings_service = GameSettingsService()
game_service = GameService()
users_service = UsersService()

@router.message(CommandStart())
async def cmd_start(message: Message, db_user, is_new_user: bool, current_game_id: int):
    
    # если новый чел, то приветствие для нового
    if is_new_user:        
        # получим текст для нового юзера
        text = await settings_service.get_text(
            current_game_id, K.GREETING_NEW_START,
            tg_username=db_user["tg_username"],
            nickname=db_user["user_nickname"]
        )
        # отобразим текст и картинку
        await message.answer_photo(WELCOME_IMAGE_URL) 
        await message.answer(text or f"Привет, {db_user['user_nickname']}!")
        
    # если повторный старт, то приветствие для повторного        
    else:
        # получим текст для повторного юзера
        text = await settings_service.get_text(
            current_game_id, K.GREETING_REPEAT_START,
            nickname=db_user["user_nickname"]
        )
        # отобразим текст и картинку
        await message.answer_photo(WELCOME_IMAGE_URL)
        await message.answer(text or f"С возвращением, {db_user['user_nickname']}!")
    
    # проверим активность его игры
    is_game_active = await game_service.is_game_active(current_game_id) # запросили да/нет    
    if is_game_active:
        await message.answer("Игра уже началась!")
    else:
        await message.answer("Игра еще не началась или уже закончилась!")
        