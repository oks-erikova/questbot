from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.types import Message

from app.services.game import GameService
from app.services.users import UsersService
from app.constants.game_settings_keys import GameSettingKey as K
from app.constants.images_url import WELCOME_IMAGE_URL
from app.models.user_model import UserModel

from loguru import logger

router = Router()

game_service = GameService()
users_service = UsersService()


@router.message(CommandStart())
async def cmd_start(message: Message, user: UserModel):
    
    logger.info("Новый пользователь")
    logger.info(user.is_new)
    logger.info(user.user_nickname)

    # если новый чел, то приветствие для нового
    if user.is_new:        
        # получим текст для нового юзера
        text = await game_service.get_game_setting_text(
            user.current_game_id, K.GREETING_NEW_START,
            tg_username=user.tg_username,
            nickname=user.user_nickname
        )
        # отобразим текст и картинку
        await message.answer_photo(WELCOME_IMAGE_URL) 
        await message.answer(text or f"Привет, {user.user_nickname}!")
        
    # если повторный старт, то приветствие для повторного        
    else:
        # получим текст для повторного юзера
        text = await game_service.get_game_setting_text(
            user.current_game_id, K.GREETING_REPEAT_START,
            nickname=user.user_nickname
        )
        # отобразим текст и картинку
        await message.answer_photo(WELCOME_IMAGE_URL)
        await message.answer(text or f"С возвращением, {user.user_nickname}!")
    
    # проверим активность его игры
    is_game_active = await game_service.is_game_active(user.current_game_id) # запросили да/нет    
    if is_game_active:
        await message.answer("Игра уже началась!")
    else:
        await message.answer("Игра еще не началась или уже закончилась!")
        