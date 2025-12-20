from aiogram.filters import BaseFilter
from aiogram.types import Message, CallbackQuery
from app.models.user_model import UserModel

from loguru import logger

ADMIN_CMD_PREFIX = "/adm_"          # все админ-команды начинаются так
ADMIN_CB_PREFIX  = "admin:"       # все админские callback начинаются так

class IsAdmin(BaseFilter):
    async def __call__(self, event: Message | CallbackQuery, **kwargs) -> bool:
        user: UserModel | None = kwargs.get("user")
        
        #logger.info(f"Filter kwargs keys: {list(kwargs.keys())}")
        #logger.info(user)
        if user and user.user_role == "admin":
            return True        
        # Не админ: отвечаем только если это админская попытка
        if isinstance(event, Message) and event.text:
            txt = event.text.strip().lower()
            cmd = txt.split()[0].split("@")[0]
            if cmd.startswith(ADMIN_CMD_PREFIX):
                await event.answer("⛔ Нет доступа.")
        elif isinstance(event, CallbackQuery) and event.data:
            if event.data.startswith(ADMIN_CB_PREFIX):
                await event.answer("⛔ Нет доступа.", show_alert=True)

        return False