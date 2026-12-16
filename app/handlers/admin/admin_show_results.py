from aiogram import Router, F
from aiogram.types import CallbackQuery
from app.models.user_model import UserModel
from app.services.game import GameService

router = Router()

game_service = GameService()

@router.callback_query(F.data == "admin:show_results")
async def cb_admin_start(call: CallbackQuery, user: UserModel):
    ok, text = await game_service.admin_show_results(user.current_game_id)

    # чтобы Telegram не крутил "часики"
    await call.answer()

    # сообщение админу
    await call.message.answer(text)


