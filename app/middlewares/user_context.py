from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, Message, CallbackQuery, Update, User as TgUser
from typing import Callable, Dict, Any, Awaitable

from app.services.users import UsersService
from app.config import settings
from app.constants.states import States as S

users_service = UsersService()

class UserContextMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any]
    ) -> Any:

        #получаем юзера из сообщения
        # 1) сначала пробуем взять пользователя из контекста aiogram (при dp.update.middleware)
        tg_user: TgUser | None = data.get("event_from_user")

        # 2) fallback: если middleware повешен на message/callback
        if tg_user is None:
            if isinstance(event, Message):
                tg_user = event.from_user
            elif isinstance(event, CallbackQuery):
                tg_user = event.from_user

        if tg_user is None:
            return await handler(event, data)
        
        message: Message | None = data.get("event_message")
        callback: CallbackQuery | None = data.get("event_callback_query")
        async def reply(text: str):
            if message:
                await message.answer(text)
            elif callback:
                if callback.message:
                    await callback.message.answer(text)
                await callback.answer()

        # получаем или создаем пользователя в БД
        user = await users_service.get_or_create_user(tg_user)        
        current_game_id = user.current_game_id
        # проверяем, если он заблочен, то выходим совсем
        if user.user_state == S.USER_BLOCKED:
            await reply("Вы заблокированы, обратитесь к администратору.")
            return

        # тут будет логика для выбора игры, если текущая игра не установлена
        # пока берем дефолтную игру из настроек 
        if not user.current_game_id:
            current_game_id = settings.default_game_id
            is_game_set = await users_service.change_current_game(user.user_id, current_game_id)
            if not is_game_set:
                await reply("Произошла ошибка при установке игры. Обратитесь к администратору.")
                return
            
        # если новый, создадим ему активную игру         
        is_new = user.is_new
        if is_new:
            await users_service.set_free_state(user.user_id, current_game_id)
        # а если не новый, то проверим. не надо ли сбросить ему экспайред
        else:
            # проверяем, не надо ли ему сбросить статус ожидания 
            expired, text = await users_service.reset_if_expired(user)
            if expired:
                await reply(text)
                return
        
        # обновим юзера еще раз, чтобы применить все настройки
        user = await users_service.get_or_create_user(tg_user)
        user.is_new = is_new #так как мы получаем повторно, поэтому надо перепривязать признак нового

        # переходим в хендлеры, передаем туда данные 
        data["user"] = user         
        return await handler(event, data)
    
