from aiogram import Bot
from aiogram.exceptions import TelegramAPIError

from app.db.repositories.user_points_repo import UserPointsRepo
from app.services.user_points import UserPointsService
from app.services.point_logic import PointLogicService
from app.utils import pluralize
from app.constants.states import States as S
from app.models.user_point_model import UserPointModel

class AdminApprovalsService:
    def __init__(self):
        self.repo = UserPointsRepo()
        self.user_points_service = UserPointsService()
        self.point_logic_service = PointLogicService()

    # получить количество точек на подтверждении
    async def get_count_pending(self, game_id: int) -> int:
        return await self.repo.count_pending(game_id)
    
    # получить данные для подтверждения
    # нужно: поинт айди, ник, текст для подтверждения, текст вопроса
    async def get_point_for_pending(self, game_id: int):
        point_for_pending = await self.repo.get_point_for_pending(game_id)
        if not point_for_pending:
            return {"type": "error",
                    "user_id": None, 
                    "point_id": None,                     
                    "user_nick": None,
                    "data_for_approve": None,                     
                    "point_type": None, 
                    "score_solve": None,
                    "question_text": None, 
                    "text": "Все точки подтверждены"}   
        
        return {"type": "point",
                "user_id": point_for_pending["user_id"],
                "point_id": point_for_pending["point_id"],                     
                "user_nick": point_for_pending["user_nickname"],
                "data_for_approve": point_for_pending["data_for_approve"], 
                "point_type": point_for_pending["point_type"], 
                "score_solve": point_for_pending["score_solve"], 
                "question_text": point_for_pending["question_text"], 
                "text": "Точка для подтверждения"}  

        
    # нажали на подтвердить точку
    async def admin_point_approve(self, bot: Bot, game_id: int, user_id: int, point_id: int ,score_solve: int):
        point = await self.user_points_service.get_user_point(user_id, point_id, game_id)
        if point and point.user_point_state == S.USER_POINT_PENDING_APPROVE:
            await self.point_logic_service.close_solved_point(user_id, point_id, score_solve, game_id, False)
            results = await self.user_points_service.get_user_results(user_id, game_id)
            word_total_score = pluralize.pluralize(results.total_score, "балл", "балла", "баллов")  
            word_score = pluralize.pluralize(score_solve, "балл", "балла", "баллов")              
            try:
                await bot.send_message(
                    user_id,
                    f"✅ Твой ответ подтвержден,  Ты заработал {score_solve} {word_score}\n"
                    f"Теперь твой баланс {results.total_score} {word_total_score}"
                )
            except TelegramAPIError:
                pass
            
            return {"type": "solved",                     
                    "text": f"Точка подтверждена."}
        
        return {"type": "error",                     
                "text": f"Точка уже была подтверждена или не требует подтверждения"}

    # нажали на отклонить точку
    async def admin_point_reject(self, bot: Bot, game_id: int, user_id: int, point_id: int ,score_solve: int):
        point = await self.user_points_service.get_user_point(user_id, point_id, game_id)
        if point and point.user_point_state == S.USER_POINT_PENDING_APPROVE:
            results = await self.point_logic_service.failed_point(user_id, point_id, game_id, False)                       
            try:
                await bot.send_message(
                    user_id,
                    f"{results['text']}"
                )
            except TelegramAPIError:
                pass
            
            return {"type": "solved",                     
                    "text": f"Точка отклонена."}
        
        return {"type": "error",                     
                "text": f"Точка уже была подтверждена или не требует подтверждения"}
    
    