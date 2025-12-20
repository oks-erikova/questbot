from aiogram import F, Router, Bot
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext

from app.models.user_model import UserModel
from app.states.admin_broadcast_states import AdminBroadcastStates

from aiogram.utils.keyboard import InlineKeyboardBuilder

from app.services.broadcast import BroadcastService

router = Router()
broadcast_service = BroadcastService()

# нажал на кнопку "отправить рассылку всем"
@router.callback_query(F.data == "admin:broadcast")
async def cb_broadcast_start(call: CallbackQuery, state: FSMContext):
    await call.answer()
    await state.set_state(AdminBroadcastStates.waiting_text)
    await call.message.answer(
        "Введите текст рассылки (одним сообщением):",
        reply_markup=broadcast_cancel_kb()
    )

@router.message(AdminBroadcastStates.waiting_text)
async def broadcast_got_text(message: Message, state: FSMContext):
    text = (message.text or "").strip()
    if not text:
        await message.answer("Пустой текст. Введите сообщение для рассылки:", reply_markup=broadcast_cancel_kb())
        return

    await state.update_data(broadcast_text=text)
    await state.set_state(AdminBroadcastStates.confirm)

    await message.answer(
        f"Предпросмотр рассылки:\n\n{text}\n\nОтправить всем участникам игры?",
        reply_markup=broadcast_confirm_kb()
    )

@router.callback_query(F.data == "admin:broadcast:cancel")
async def cb_broadcast_cancel(call: CallbackQuery, state: FSMContext):
    await call.answer()
    await state.clear()
    await call.message.answer("Рассылка отменена.")


@router.callback_query(F.data == "admin:broadcast:send")
async def cb_broadcast_send(call: CallbackQuery, state: FSMContext, user: UserModel, bot: Bot):
    await call.answer()
    data = await state.get_data()
    text = data.get("broadcast_text")
    if not text:
        await call.message.answer("Текст рассылки не найден. Запустите рассылку заново.")
        await state.clear()
        return

    await call.message.answer("Запускаю рассылку…")  # без ожиданий/таймингов, просто факт

    stats = await broadcast_service.broadcast(bot, user.current_game_id, text)

    await state.clear()
    await call.message.answer(
        f"Готово.\n"
        f"Всего: {stats.total}\n"
        f"Отправлено: {stats.sent}\n"
        f"Заблокировали бота: {stats.blocked}\n"
        f"Ошибки: {stats.failed}"
    )







# клавиатуры
def broadcast_cancel_kb():
    kb = InlineKeyboardBuilder()
    kb.button(text="❌ Отмена", callback_data="admin:broadcast:cancel")
    return kb.as_markup()

def broadcast_confirm_kb():
    kb = InlineKeyboardBuilder()
    kb.button(text="✅ Отправить", callback_data="admin:broadcast:send")
    kb.button(text="❌ Отмена", callback_data="admin:broadcast:cancel")
    kb.adjust(1)
    return kb.as_markup()