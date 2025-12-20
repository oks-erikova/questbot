from aiogram import Router, F
from aiogram.types import CallbackQuery
from app.models.user_model import UserModel
from app.services.game import GameService

router = Router()

game_service = GameService()

@router.callback_query(F.data == "admin:start")
async def cb_admin_start(call: CallbackQuery, user: UserModel):
    ok, text = await game_service.start_game(user.current_game_id)

    # чтобы Telegram не крутил "часики"
    await call.answer()

    # сообщение админу
    await call.message.answer(text)


@router.callback_query(F.data == "admin:stop")
async def cb_admin_stop(call: CallbackQuery, user: UserModel):
    ok, text = await game_service.stop_game(user.current_game_id)

    if ok:
        await call.answer()
        await call.message.answer(text)
    else:
        await call.answer(text, show_alert=True)