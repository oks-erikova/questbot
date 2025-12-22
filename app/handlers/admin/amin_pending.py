from aiogram import Router, F, Bot
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton

from app.models.user_model import UserModel
from app.services.admin_approvals import AdminApprovalsService
from app.constants.points_types import PointsTypes as PT

from app.utils import pluralize
from loguru import logger

router = Router()
admin_approvals_service = AdminApprovalsService()

# нажали кнопку в адми меню "подтверждение точек"
@router.callback_query(F.data == "admin:pending")
async def cb_pending_open(callback: CallbackQuery, user: UserModel):
    await callback.answer()
    
    total = await admin_approvals_service.get_count_pending(user.current_game_id)
    if total <= 0:
        await callback.message.answer("✅ Очередь подтверждений пуста.")
        return

    offer_approve__kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(
                text= "Подтвердить точку", 
                callback_data="admin:offer_approve_yes"
                )
            ]
        ]
    )
    #выдадим ответ
    word_point = pluralize.pluralize(total, "точка", "точки", "точек")
    word_wait = pluralize.pluralize(total, "ожидает", "ожидают", "ожидают")
    await callback.message.answer(
        f"Всего {word_wait} подтверждения {total} {word_point}.",
        reply_markup=offer_approve__kb,
    )

# нажал "подтвердить точку"
@router.callback_query(F.data == "admin:offer_approve_yes")
async def cb_offer_approve_yes(callback: CallbackQuery, user: UserModel):
    await callback.answer()
    logger.info("admin:offer_approve_yes")
    # получим данные по точке, юзеру
    # выдадим ответ и кнопки "подтвердить" или "не подтвердить"    
    result  = await admin_approvals_service.get_point_for_pending(user.current_game_id)

    # Если это фото — пришлём фото отдельным сообщением (file_id лежит в data_for_approve)
    if result["point_type"] == PT.POINT_TYPE_PHOTO and result["data_for_approve"]:
        await callback.message.answer(f"Вопрос: {result["question_text"]}\n"
                                    f"📷 Ответ юзера {result["user_nick"]}, фото ниже", 
                                    reply_markup=pending_kb(result))        
        await callback.message.answer_photo(result["data_for_approve"])
        return

    # Иначе — текст/код/что угодно, надо доделать, пока нет
    #answer = result["data_for_approve"] or "(пусто)"
    await callback.message.answer(f"Это не фото точка, их пока не подтверждаем")

# клавиатура для подтверждения точки
def pending_kb(item: dict) -> InlineKeyboardMarkup:
    user_id = item["user_id"]
    point_id = item["point_id"]
    score_solve = item["score_solve"]
   
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="✅ Принять", 
                                  callback_data=f"admin:pending_approve:{user_id}:{point_id}:{score_solve}")],
            [InlineKeyboardButton(text="❌ Отклонить", 
                                  callback_data=f"admin:pending_reject:{user_id}:{point_id}:{score_solve}")],
        ]
    )

# подтверждаем точку
@router.callback_query(F.data.startswith("admin:pending_approve"))
async def cb_pending_approve(callback: CallbackQuery, user: UserModel, bot: Bot):
    await callback.answer()
    _, _, user_id_str, point_id_str, score_solve_str = callback.data.split(":")  
    user_id = int(user_id_str)
    point_id = int(point_id_str)
    score_solve = int(score_solve_str)
    results = await admin_approvals_service.admin_point_approve(bot ,user.current_game_id, user_id, point_id, 
                                                                score_solve)
    if results["type"] == "error":
        await callback.message.answer(f"Не удалось подтвердить: {results["type"]}")
    await callback.message.answer(f"Точка подтверждена.")
    
        
# отклоняем точку
@router.callback_query(F.data.startswith("admin:pending_reject"))
async def cb_pending_reject(callback: CallbackQuery, user: UserModel, bot: Bot):
    await callback.answer()
    _, _, user_id_str, point_id_str, score_solve_str = callback.data.split(":")  
    user_id = int(user_id_str)
    point_id = int(point_id_str)
    score_solve = int(score_solve_str)
    results = await admin_approvals_service.admin_point_reject(bot ,user.current_game_id, user_id, point_id, 
                                                                score_solve)
    if results["type"] == "error":
        await callback.message.answer(f"Не удалось отклонить: {results["type"]}")
    await callback.message.answer(f"Точка отклонена.")

