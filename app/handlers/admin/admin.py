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


#@router.callback_query(lambda c: c.data == "admin:start")
#async def cb_admin_start(call: CallbackQuery):
#    await call.answer("Старт игры: в следующей задаче", show_alert=True)

#@router.callback_query(lambda c: c.data == "admin:stop")
#async def cb_admin_stop(call: CallbackQuery):
#    await call.answer("Стоп игры: в следующей задаче", show_alert=True)

#@router.callback_query(lambda c: c.data == "admin:broadcast")
#async def cb_admin_broadcast(call: CallbackQuery):
#    await call.answer("Рассылка: в следующей задаче", show_alert=True)

@router.callback_query(lambda c: c.data == "admin:pending")
async def cb_admin_pending(call: CallbackQuery):
    await call.answer("Подтверждения: в следующей задаче", show_alert=True)

def admin_menu_kb():
    kb = InlineKeyboardBuilder()
    kb.button(text="▶️ Старт игры", callback_data="admin:start")
    kb.button(text="⏹ Стоп игры", callback_data="admin:stop")
    kb.button(text="📣 Сообщение всем", callback_data="admin:broadcast")
    kb.button(text="✅ Подтверждения", callback_data="admin:pending")
    kb.adjust(1)
    return kb.as_markup()
    
        