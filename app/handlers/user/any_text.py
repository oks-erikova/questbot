from aiogram import Router, F
from aiogram.types import Message
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

from app.services.users import UsersService
from app.services.game_logic import GameLogicService
from app.constants.states import States as S
from app.services.game import GameService
from app.models.user_model import UserModel

router = Router()
users_service = UsersService()
game_logic_service = GameLogicService()
game_service = GameService()

#ввод любого текста в чат
@router.message(F.text)
async def any_text(message: Message, user: UserModel):
        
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

    # если статус - ждем ответ, это или текстовый ответ на задание или кодовое слово    
    if user.user_state == S.USER_WAITING_SIMPLE_ANSWER:
        #result = await game_logic_service.handle_answer(db_user, message.text, current_game_id )
        # тут будет логика
        await message.answer("Скоро мы научимся проверять ответы")
        return

    # если статус - свободен, то тогда воспринимаем, это как новый код
    if user.user_state == S.USER_FREE:
        # обработаем ответ пользователя
        code = message.text.strip() 
        result = await game_logic_service.handle_code_free(user.user_id, code, user.current_game_id)
        #проверим результат, если там надо показать окошко с кнопками, то показываем его
        await message.answer(result["text"])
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
    if user.user_state == S.USER_WAITING_TEST_ANSWER:        
        await message.answer("Чтобы ответить на вопрос, нажмите на кнопку или нажмите кнопку Отмена, чтобы не отвечать")
        return
    
    # если статус = ждет ответа на фото задание, то вообще выходим, так как там тип другой у ответа
    if user.user_state == S.USER_WAITING_PHOTO:        
        await message.answer("Чтобы ответить на фото-задание, отправьте фотку")
        return

    