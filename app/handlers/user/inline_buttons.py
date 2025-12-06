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
from app.models.user_model import UserModel
from app.constants.states import States as S
from app.constants.points_types import PointsTypes as PT

from loguru import logger

router = Router()
users_service = UsersService()
game_service = GameService()
game_logic_service = GameLogicService()

#команда отменить ввод ника
@router.callback_query(F.data == "cancel_set_nickname")
async def cancel_set_nick_cb(callback: CallbackQuery, user: UserModel):
    # проверим, что пользователь реально в статусе ожидание ника
    if user.user_state == S.USER_WAITING_NICKNAME:
        # очистим статус у пользака
        await users_service.clear_state(user.user_id, user.current_game_id)
        # дополнительное сообщение в чат
        await callback.message.answer("Ты в свободном режиме.")
    else:
        await callback.message.answer("Ожидание нового ника уже закончилось, чтобы сменить ник, воспользуйся меню.")
    # уберем кнопку 
    await callback.message.edit_reply_markup(reply_markup=None)  # убрали кнопку
    # отвечаем на callback (чтобы не крутился спиннер)
    await callback.answer("Ок, смену ника отменили.")
    

#команда играть в игру
@router.callback_query(F.data.startswith("play_the_game:"))
async def play_the_game_cb(callback: CallbackQuery, user: UserModel):    
    _, point_id_str = callback.data.split(":", 1)
    point_id = int(point_id_str)
    show_game_settings = game_logic_service.show_game(user, point_id)

    result_type = show_game_settings["type"]
    result_text = show_game_settings["text"]
    result_image_url = show_game_settings["image_url"]
    result_options = show_game_settings["options"]

    # результат может быть или ошибка, или показать 
    if result_type == "error":
        await callback.answer(result_text)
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
                            callback_data=f"test_answer:{opt['code']}:{point_id}",
                        )
                    )
                rows.append(row)
            reply_markup = InlineKeyboardMarkup(inline_keyboard=rows)
        else: #в любом другом случае делаем нопку отменить ввод
            reply_markup = InlineKeyboardMarkup(
                inline_keyboard=[
                    [InlineKeyboardButton(
                        text="Отменить ввод ответа (попытка спишется)", 
                        callback_data="cancel_game_answer"
                        )
                    ]
                ]
            )
        
        await callback.message.answer(
                    result_text, 
                    reply_markup=reply_markup
                    )
        await callback.answer()




    # проверим, что юзер в свободном режиме, иначе он не может играть, пока не закончит прошлое
    #if user.user_state != S.USER_FREE:
    #    await callback.message.answer("Необходимо сначала выполнить другое задание")
    #    return
    
    # получим тип точки, текст задания и варианты ответов для теста
    #point = await game_service.get_point_by_id(point_id, user.current_game_id)
    #if not point:
    #    await callback.message.answer("Произошла ошибка при получении данных, обратитесь к администратору")
    #    return

    # если точка не таск, задание или фото, то не можем играть, на всякий случай проверяем 
    #if point.point_type == PT.POINT_TYPE_SIMPLE:  
    #    await callback.message.answer("Для этого типа точки не бывает таких заданий")
    #    return

    # если задание или фото задание, то выдаем картинку, текст и кнопку "отменить" 
    #if point.point_type == PT.POINT_TYPE_TASK or point.point_type == PT.POINT_TYPE_PHOTO:
    #    # переведм в нужный статус
    #    await users_service.set_waiting_answer(user.user_id, user.current_game_id, point.point_type,
    #                                           point.point_id, point.wait_ttl_sec)
    
    

        

        #создадим кнопку        
    #    cancel_answer_kb = InlineKeyboardMarkup(
    #        inline_keyboard=[
    #            [InlineKeyboardButton(
    #                text="Отменить ввод ответа (попытка спишется)", 
    #                callback_data="cancel_game_answer"
    #                )
    #            ]
    #        ]
    #    )
    #    if result_image_url:
    #        await callback.message.answer_photo(result_image_url)
        
    
    # если тест, то выдаем картинку, текст и варианты ответов, без кнопки "отменить"     
    #logger.info(point.point_type)
    #if point.point_type == PT.POINT_TYPE_TEST:
    #    # переведм в нужный статус
    #    print ("зашли в тест тайп")
    #    if not point.point_options:
    #        await callback.answer("Точка не настроена")
    #        return
        
    #    await users_service.set_waiting_answer(user.user_id, user.current_game_id, point.point_type,
    #                                           point.point_id, point.wait_ttl_sec)
        # создадим кнопки, в каждой текст берем из точки, а ответ передаем в параметры 
        # Потом будем сравнивать с ответом
    #    opts = list(point.point_options.items()) 
    #    answer1 = opts[0][1]
    #    answer2 = opts[1][1]
    #    answer3 = opts[2][1]
    #    answer4 = opts[3][1]
    #    logger.info(f"Ответы на вопрос: {answer1}, {answer2}, {answer3}, {answer4}")

     #   keyboard_answers = InlineKeyboardMarkup(
     #       inline_keyboard=[
     #           [
     #               InlineKeyboardButton(text=opts[0][0], 
     ###                                    callback_data=f"test_answer:{answer1}:{point.point_id}"),
       #             InlineKeyboardButton(text=opts[1][0], 
    #                                     callback_data=f"test_answer:{answer2}:{point.point_id}"),
    #            ],
    #            [
    #                InlineKeyboardButton(text=opts[2][0], 
    #                                     callback_data=f"test_answer:{answer3}:{point.point_id}"),
    #                InlineKeyboardButton(text=opts[3][0], 
    #                                     callback_data=f"test_answer:{answer4}:{point.point_id}"),
    #            ],
    #        ]
    #    )
        
    #    await callback.message.answer(
    #        point.question_text, 
    #        reply_markup=keyboard_answers
    #        )


    await callback.message.answer(f"Скоро я научусь показывать задание {point_id}")
    await callback.message.edit_reply_markup(reply_markup=None)  # убрали кнопку
    await callback.answer("ОК, Скоро я научусь показывать задание")


#команда jответил на тест
@router.callback_query(F.data.startswith("test_answer:"))
async def test_answer_cb(callback: CallbackQuery, user: UserModel):    
    _, answer_code, point_id_str = callback.data.split(":", 2)
    point_id = int(point_id_str)
    await callback.message.answer(f"Ты ответил на тест вот этим {answer_code}")
    logger.info(f"Обработка кнопки ответа на тест{answer_code}")
    # юзер может ответит на тест, если он сейчас в ожидании ответа на тест по этой точке
    # 
    if user.user_state == S.USER_WAITING_TEST_ANSWER and user.state_point_id == point_id:
        result = await game_logic_service.check_answer(user, answer_code)
        # тут будет логика
        await callback.message.answer(result["text"])
        await callback.message.answer("Скоро мы научимся проверять ответы")
        return
    await callback.message.answer(f"Сейчас от тебя ожидается другой ответ")
    # теперь answer_code = "1_3" или "4_1" или любой другой
    print(answer_code)

#обработка команды /setnickname
@router.callback_query(F.data == "set_nickname")
async def set_nickname_cb(callback: CallbackQuery, user: UserModel):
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


