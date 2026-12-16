from aiogram import Router, F
from aiogram.types import CallbackQuery
from app.models.user_model import UserModel
from app.services.game import GameService

router = Router()

game_service = GameService()

@router.callback_query(F.data == "admin:show_results")
async def cb_admin_start(call: CallbackQuery, user: UserModel):

    await call.answer()
    _, data = await game_service.admin_show_results(user.current_game_id)

    if isinstance(data, str):
        text = data
    elif not data:
        text = "Результатов пока нет."
    else:
        text = "\n".join(
            f"{row.place}. {row.user_nick} — {row.point_count} очков"
            for row in data
        )

    await call.message.answer(text, parse_mode=None)






