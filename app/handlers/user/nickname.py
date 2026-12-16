from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

from app.services.users import UsersService
from app.services.submission import SubmissionService
from app.models.user_model import UserModel

from app.constants import messages
from app.constants.points_types import PointsTypes as PT
from app.constants.states import States as S

router = Router()
users_service = UsersService()
submission_service = SubmissionService()

#обработка команды /changenickname
@router.message(Command("changenickname"))
async def cmd_change_nick(message: Message, user: UserModel):    
    #временная заглушка
    await message.answer("Вы прислали неправильный запрос, следуйте правилам игры")
    return
    
    # добавляем саб
    await submission_service.add_submission(user.user_id, user.state_point_id, PT.SUBMISSION_TYPE_COMMAND, 
                                                       "/changenickname", user.current_game_id)       
    # проверим, что юзер во фри
    if user.user_state == S.USER_FREE:
        #создадим кнопку
        set_nickname_kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(
                    text= "Сменить ник", 
                    callback_data="set_nickname"
                    )
                ]
            ]
        )
        #выдадим ответ
        await message.answer(
            "Чтобы сменить ник, нажми на кнопку 🙂",
            reply_markup=set_nickname_kb,
        )
    # проверим, что юзер во фри
    elif user.user_state == S.USER_WAITING_NICKNAME:        
        await message.answer("Ждем от тебя ввода нового ника!")
    else:
        await message.answer("Сначала выполни задание")


    

