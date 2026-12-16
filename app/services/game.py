from app.db.repositories.game_repo import GameRepo
from asyncpg import Record
from typing import Optional, Any

from app.models.point_model import PointModel
from app.models.admin_results_model import AdminResultsModel

from app.constants.states import States as S

# сервис для всех методов работы с игровыми справочниками: 
# получение данных по игре, ее настройкам и получение данных точки
class GameService:
    def __init__(self):
        self.repo = GameRepo()
    
    # проверим активность игры
    async def is_game_active(self, game_id: int) -> bool:
        game = await self.repo.get_game(game_id)
        # если игры нет или она не активная        
        if game and game["status"] == S.GAME_ACTIVE:
            return True
        return False
    
    # получим значение игровой настройки        
    async def get_game_setting(self, game_id: int, key: str) -> Optional[dict[str, Any]]:
        return await self.repo.get_game_setting(game_id, key)

    # получим из настройки игры текст, подставим мета и отдадим
    async def get_game_setting_text(self, game_id: int, key: str, **vars) -> str | None:
        value = await self.get_game_setting(game_id, key)
        if not value:
            return None
        text = value.get("text")
        if not text:
            return None
        return text.format(**vars) # подставим мета
    
    # получить данные по игровой точке
    async def get_point(self, code: str, game_id: int) -> Optional[PointModel]:                
        point = await self.repo.get_point_by_code(code, game_id)
        if point:
            return PointModel(
                    point_id = point['point_id'],
                    point_code = point['point_code'],
                    point_type = point['point_type'],
                    score_take = point['score_take'],
                    score_solve = point['score_solve'],
                    max_attempts = point['max_attempts'],
                    wait_ttl_sec = point['wait_ttl_sec'],
                    question_text = point['question_text'],
                    question_image_url = point['question_image_url'],
                    required_points = point['required_points'],
                    point_options = point['point_options'],
                    correct_answer = point['correct_answer'],
                    message_answer = point['message_answer'],
                    confirmation_required = point['confirmation_required'],
            )
        else:
            return None
        
    
    # получить данные по игровой точке по айди
    async def get_point_by_id(self, point_id: int, game_id: int) -> Optional[PointModel]:                
        point = await self.repo.get_point_by_id(point_id, game_id)
        if point:
            return PointModel(
                    point_id = point['point_id'],
                    point_code = point['point_code'],
                    point_type = point['point_type'],
                    score_take = point['score_take'],
                    score_solve = point['score_solve'],
                    max_attempts = point['max_attempts'],
                    wait_ttl_sec = point['wait_ttl_sec'],
                    question_text = point['question_text'],
                    question_image_url = point['question_image_url'],
                    required_points = point['required_points'],
                    point_options = point['point_options'],
                    correct_answer = point['correct_answer'],
                    message_answer = point['message_answer'],
                    confirmation_required = point['confirmation_required'],
            )
        else:
            return None
      
        
    # стартуем игру
    async def start_game(self, game_id: int) -> tuple[bool, str]:
        game = await self.repo.get_game(game_id)
        if not game:
            return False, "Игра не найдена."

        if game["status"] == S.GAME_ACTIVE:
            return False, "Игра уже запущена."

        #if game["status"] == S.GAME_ENDED:
        #    return False, "Игра уже завершена. Повторный старт запрещён."

        ok = await self.repo.set_game_status(game_id, 'active')
        if not ok:
            # например, если параллельно второй админ уже запустил
            return False, "Игра уже запущена (или не удалось обновить статус)."

        return True, "✅ Игра запущена!"
    
    # остановить игру
    async def stop_game(self, game_id: int) -> tuple[bool, str]:
        game = await self.repo.get_game(game_id)
        if not game:
            return False, "Игра не найдена."

        if game["status"] == "ended":
            return False, "Игра уже завершена."

        # если хочешь запретить завершать planned:
        # if game["status"] == "planned":
        #     return False, "Игра ещё не запущена. Сначала запустите игру."

        ok = await self.repo.set_game_status(game_id, 'ended')
        if not ok:
            return False, "Игра уже завершена (или не удалось обновить статус)."

        return True, "⏹ Игра завершена!"

    # показать результаты админу
    async def admin_show_results(self, game_id: int) -> tuple[bool, list[AdminResultsModel] | str]:    
        game = await self.repo.get_game(game_id)
        if not game:
            return False, "Игра не найдена."

        if game["status"] == "ended":
            return False, "Игра уже завершена."

        
        rows = await self.repo.get_results_by_game(game_id)
        return True, [
            AdminResultsModel(
                place=row["place"],
                user_nick=row["user_nick"],
                point_count=row["point_count"],
            )
            for row in rows
        ]
        