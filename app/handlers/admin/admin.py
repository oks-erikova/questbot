from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery
from aiogram.utils.keyboard import InlineKeyboardBuilder

from app.models.user_model import UserModel

router = Router()

#обработка команды /admin
@router.message(Command("adm_admin"))
async def cmd_admin(message: Message, user: UserModel):
    await message.answer("🛠 Админ-панель", reply_markup=admin_menu_kb())

def admin_menu_kb():
    kb = InlineKeyboardBuilder()
    kb.button(text="▶️ Старт игры", callback_data="admin:start")
    kb.button(text="⏹ Стоп игры", callback_data="admin:stop")
    kb.button(text="📣 Сообщение всем", callback_data="admin:broadcast")
    kb.button(text="✅ Подтверждения", callback_data="admin:pending")
    kb.button(text="Результаты", callback_data="admin:show_results")
    kb.adjust(1)
    return kb.as_markup()
    
        