from aiogram import Router, F
from aiogram.types import Message
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

from app.services.users import UsersService
from app.services.game_logic import GameLogicService
from app.constants.states import States as S
from app.services.game import GameService
from app.models.user_model import UserModel
from app.constants import messages

router = Router()
users_service = UsersService()
game_logic_service = GameLogicService()
game_service = GameService()

from loguru import logger

#ввод любого текста в чат
@router.message(F.text)
async def any_text(message: Message, user: UserModel):
        
    logger.info("Зашли в any_text")

    # Если статус - ждём ник
    if user.user_state == S.USER_WAITING_NICKNAME:
        new_nickname = message.text.strip()
                
        # попробуем сменить ник
        is_nickname_set = await users_service.change_nickname(user.user_id, new_nickname)
        # если ник занят, ошибка, выходим из обработки, чтобы пользователь мог задать другой ник
        if not is_nickname_set:
            await message.answer("Такой ник уже занят. Введи другой.")
            return
        # если сменился, то сбрасываем статус ожидания ника и выходим        
        await users_service.clear_state(user.user_id, user.current_game_id)
        await message.answer(f"Ник сохранён: {new_nickname}")
        return

    # для остальных обработок проверим, активная ли игра 
    is_game_active = await game_service.is_game_active(user.current_game_id) # запросили да/нет  
    if not is_game_active:
        await message.answer("Игра еще не началась или уже закончилась")
        return

    logger.info(f"Статус пользователя: {user.user_state}")

    # если статус - ждем ответ, это или текстовый ответ на задание или кодовое слово    
    if user.user_state == S.USER_WAITING_SIMPLE_ANSWER:
        answer = message.text.strip()
        result = await game_logic_service.check_simple_answer(user, answer)
        # тут будет логика
        await message.answer(result["text"])
        await message.answer("Скоро мы научимся проверять ответы")
        return

    # если статус - свободен, то тогда воспринимаем, это как новый код
    if user.user_state == S.USER_FREE:
        # обработаем ответ пользователя
        code = message.text.strip() 
        result = await game_logic_service.handle_code_free(user.user_id, code, user.current_game_id)
        #проверим результат, если там надо показать окошко с кнопками, то показываем его
        await message.answer(result["text"])
        logger.info(f"Результат обработки: {result["type"]}")
        # если вернули , что там активная точка задание, тест или фото, то показываем инлайн кнопки 
        # с предложением сыграть в игру
        if result["type"] == "suggest_task":
            kb = InlineKeyboardMarkup(
                inline_keyboard=[
                    [
                        InlineKeyboardButton(
                        text=messages.PLAY_BUTTON_GAME_TEXT,
                        callback_data=f"play_the_game:{result["point_id"]}"
                        )
                    ]
                ]
            )
            await message.answer(messages.SUGGEST_GAME_TEXT, reply_markup=kb)
            return

    # если статус = ждет ответа на тест, то вообще выходим, так как там тип другой у ответа
    if user.user_state == S.USER_WAITING_TEST_ANSWER:        
        await message.answer("Чтобы ответить на вопрос, нажмите на кнопку или нажмите кнопку Отмена, чтобы не отвечать")
        return
    
    # если статус = ждет ответа на фото задание, то вообще выходим, так как там тип другой у ответа
    if user.user_state == S.USER_WAITING_PHOTO:        
        await message.answer("Чтобы ответить на фото-задание, отправьте фотку")
        return

