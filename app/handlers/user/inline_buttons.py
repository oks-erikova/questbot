from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import (
    Message,
    CallbackQuery,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
)

from app.services.users import UsersService
from app.services.game import GameService
from app.services.game_logic import GameLogicService
from app.services.point_logic import PointLogicService
from app.services.submission import SubmissionService
from app.models.user_model import UserModel
from app.constants.states import States as S
from app.constants.points_types import PointsTypes as PT

from loguru import logger

router = Router()
users_service = UsersService()
game_service = GameService()
game_logic_service = GameLogicService()
point_logic_service = PointLogicService()
submission_service = SubmissionService()

#кнопка отменить ввод ника
@router.callback_query(F.data == "cancel_set_nickname")
async def cancel_set_nick_cb(callback: CallbackQuery, user: UserModel):
    # добавляем саб
    await submission_service.add_submission(user.user_id, user.state_point_id, PT.SUBMISSION_TYPE_INLINE_COMMAND, 
                                                       "cancel_set_nickname", user.current_game_id)  
    # проверим, что пользователь реально в статусе ожидание ника
    if user.user_state == S.USER_WAITING_NICKNAME:
        # очистим статус у пользака
        await users_service.set_free_state(user.user_id, user.current_game_id)
        # дополнительное сообщение в чат
        await callback.message.answer("Ожидание ввода нового ника отменено.")
    else:
        await callback.message.answer("Ожидание нового ника уже закончилось, чтобы сменить ник, воспользуйся меню.")
    # уберем кнопку 
    await callback.message.edit_reply_markup(reply_markup=None)  # убрали кнопку
    # отвечаем на callback (чтобы не крутился спиннер)
    await callback.answer("Ок")
    

#кнопка играть в игру
@router.callback_query(F.data.startswith("play_the_game:"))
async def play_the_game_cb(callback: CallbackQuery, user: UserModel):    
    _, point_id_str = callback.data.split(":", 1)
    # добавляем саб
    await submission_service.add_submission(user.user_id, user.state_point_id, PT.SUBMISSION_TYPE_INLINE_COMMAND, 
                                                       "play_the_game", user.current_game_id)  
    point_id = int(point_id_str)
    show_game_settings = await game_logic_service.show_game(user, point_id)

    result_type = show_game_settings["type"]
    result_text = show_game_settings["text"]
    result_image_url = show_game_settings["image_url"]
    result_options = show_game_settings["options"]

    # результат может быть или ошибка, или показать 
    if result_type == "error":
        await callback.message.answer(result_text)
        await callback.message.edit_reply_markup(reply_markup=None)
        await callback.answer()
        return

    # если по результату проверки поняли, что надо показать
    # то мы формируем клавиатуру и потом показываем ответ
    
    #  если есть картинка, то покажем ее для любого задания
    if result_type == "show":
        if result_image_url:
            await callback.message.answer_photo(result_image_url)
        
        reply_markup = None
        # если есть опции, то покажем их
        if result_options:
            rows: list[list[InlineKeyboardButton]] = []
            for i in range(0, len(result_options), 2):
                chunk = result_options[i:i+2]   # кусок по 2 элемента
                row: list[InlineKeyboardButton] = []
                for opt in chunk:
                    row.append(
                        InlineKeyboardButton(
                            text=opt["text"],
                            callback_data=f"test_answer:{opt['code']}:{point_id}"
                        )
                    )
                rows.append(row)
            reply_markup = InlineKeyboardMarkup(inline_keyboard=rows)
        else: #в любом другом случае делаем нопку отменить ввод
            reply_markup = InlineKeyboardMarkup(
                inline_keyboard=[
                    [InlineKeyboardButton(
                        text="Отменить ввод ответа (попытка спишется!)", 
                        callback_data=f"cancel_game_answer:{point_id}"  
                        )
                    ]
                ]
            )
        
        await callback.message.answer(
                    result_text, 
                    reply_markup=reply_markup
                    )
        await callback.message.edit_reply_markup(reply_markup=None)
        await callback.answer()

    #await callback.message.answer("Не смогли обработать кнопку игры в игру, обратись к админу")
    

#кнопка отменить ввод задания
@router.callback_query(F.data.startswith("cancel_game_answer:"))
async def cancel_game_answer_cb(callback: CallbackQuery, user: UserModel):
    _, point_id_str = callback.data.split(":", 1)
    # добавляем саб
    await submission_service.add_submission(user.user_id, user.state_point_id, PT.SUBMISSION_TYPE_INLINE_COMMAND, 
                                                       "cancel_game_answer", user.current_game_id)
    logger.info ("Вошли")
    point_id = int(point_id_str)
    text = await game_logic_service.handle_cancel_game_answer(user, point_id)
    await callback.message.answer(text)   
    await callback.message.edit_reply_markup(reply_markup=None)  # убрали кнопку
    # отвечаем на callback (чтобы не крутился спиннер)
    await callback.answer("Ок")

#команда jответил на тест
@router.callback_query(F.data.startswith("test_answer:"))
async def test_answer_cb(callback: CallbackQuery, user: UserModel):    
    _, answer_code, point_id_str = callback.data.split(":", 2)
    # добавляем саб
    await submission_service.add_submission(user.user_id, user.state_point_id, PT.SUBMISSION_TYPE_INLINE_COMMAND, 
                                                       "test_answer", user.current_game_id)  
    point_id = int(point_id_str)
    result = await game_logic_service.handle_test(user, point_id, answer_code)
    await callback.message.answer(result["text"])
    await callback.message.edit_reply_markup(reply_markup=None)
    await callback.answer()
  
    
#обработка команды /setnickname
@router.callback_query(F.data == "set_nickname")
async def set_nickname_cb(callback: CallbackQuery, user: UserModel):
    # добавляем саб
    await submission_service.add_submission(user.user_id, user.state_point_id, PT.SUBMISSION_TYPE_INLINE_COMMAND, 
                                                       "set_nickname", user.current_game_id) 
    await users_service.set_waiting_nickname(user.user_id,user.current_game_id)
    #создадим кнопку
    cancel_kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(
                text="Отменить ввод", 
                callback_data="cancel_set_nickname"
                )
            ]
        ]
    )
    #выдадим ответ
    await callback.message.answer(
        "Введи новый ник 🙂",
        reply_markup=cancel_kb,
    )


