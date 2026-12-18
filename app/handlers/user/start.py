from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.types import Message, URLInputFile

from app.services.game import GameService
from app.services.users import UsersService
from app.services.submission import SubmissionService
from app.constants.game_settings_keys import GameSettingKey as K
from app.constants.images_url import WELCOME_IMAGE_URL
from app.models.user_model import UserModel

from loguru import logger
from app.constants.points_types import PointsTypes as PT

router = Router()

game_service = GameService()
users_service = UsersService()
submission_service = SubmissionService()


@router.message(CommandStart())
async def cmd_start(message: Message, user: UserModel):
    # добавляем саб
    await submission_service.add_submission(user.user_id, user.state_point_id, PT.SUBMISSION_TYPE_COMMAND, 
                                                       "/start", user.current_game_id)   
    # если новый чел, то приветствие для нового
    if user.is_new:        
        # получим текст для нового юзера
        text = await game_service.get_game_setting_text(
            user.current_game_id, K.GREETING_NEW_START,
            tg_username=user.tg_username,
            nickname=user.user_nickname
        )
        # отобразим текст и картинку
        #await message.answer_photo(WELCOME_IMAGE_URL) 
        await message.answer_photo(URLInputFile(WELCOME_IMAGE_URL, filename="welcome.jpg"))
        await message.answer(text or f"Привет, {user.user_nickname}!",
                              parse_mode="HTML")
        
    # если повторный старт, то приветствие для повторного        
    else:
        # получим текст для повторного юзера
        text = await game_service.get_game_setting_text(
            user.current_game_id, K.GREETING_REPEAT_START,
            nickname=user.user_nickname
        )
        # отобразим текст и картинку
        #await message.answer_photo(WELCOME_IMAGE_URL)
        await message.answer_photo(URLInputFile(WELCOME_IMAGE_URL, filename="welcome.jpg"))
        await message.answer(text or f"С возвращением, {user.user_nickname}!", 
                              parse_mode="HTML")
    
    # проверим активность его игры
    is_game_active = await game_service.is_game_active(user.current_game_id) # запросили да/нет    
    if is_game_active:
        await message.answer("Игра уже началась!")
    else:
        await message.answer("Игра еще не началась или уже закончилась!")
        