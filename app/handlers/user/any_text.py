from aiogram import Router, F
from aiogram.types import Message
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

from app.services.users import UsersService
from app.services.game_logic import GameLogicService
from app.constants.states import States as S
from app.services.game import GameService

router = Router()
users_service = UsersService()
game_logic_service = GameLogicService()
game_service = GameService()

#ввод любого текста в чат
@router.message(F.text)
async def any_text(message: Message, db_user, current_game_id: int):
    
    # получим статус пользователя
    state = db_user["user_state"]

    # Если статус - ждём ник
    if state == S.USER_WAITING_NICKNAME:
        new_nick = message.text.strip()
        user_id = db_user["user_id"]
        
        # попробуем сменить ник
        is_nickname_set = await users_service.change_nickname(user_id,new_nick)
        # если ник занят, ошибка, выходим из обработки, чтобы пользователь мог задать другой ник
        if not is_nickname_set:
            await message.answer("Такой ник уже занят. Введи другой.")
            return
        # если сменился, то сбрасываем статус ожидания ника и выходим        
        await users_service.clear_state(db_user["user_id"])
        await message.answer(f"Ник сохранён: {new_nick}")
        return

    # для остальных обработок проверим, активная ли игра 
    is_game_active = await game_service.is_game_active(current_game_id) # запросили да/нет  
    if not is_game_active:
        await message.answer("Игра еще не началась или уже закончилась")
        return

    # если статус - ждем ответ, это или текстовый ответ на задание или кодовое слово    
    if state == S.USER_WAITING_SIMPLE_ANSWER:
        result = await game_logic_service.handle_answer(db_user, message.text, current_game_id )
        await message.answer(result["text"])
        return

    # если статус - свободен, то тогда воспринимаем, это как новый код
    if state == S.USER_FREE:
        result = await game_logic_service.handle_code_free(db_user, message.text, current_game_id)
        #проверим результат, если там надо показать окошко с кнопками, то показываем его
        await message.answer(result["text"],result["point_type"] )
        # если вернули , что там активная точка задание, тест или фото, то показываем инлайн кнопки 
        # с предложением сыграть в игру

       # kb = InlineKeyboardMarkup(
       #     inline_keyboard=[
       #     [
       #         InlineKeyboardButton(
       #         text="Ответить",
       #         callback_data=f"answer:{point_type}"
       #     )
       # ]   
       #     ]
       # )
       # await message.answer("Выбери:", reply_markup=kb)
        return

    # если статус = ждет ответа на тест, то вообще выходим, так как там тип другой у ответа
    if state == S.USER_WAITING_TEST_ANSWER:        
        await message.answer("Чтобы ответить на вопрос, нажмите на кнопку или нажмите кнопку Отмена, чтобы не отвечать")
        return

    