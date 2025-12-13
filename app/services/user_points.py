from typing import Optional
from asyncpg import Record

from app.db.repositories.user_points_repo import UserPointsRepo
from app.db.repositories.game_repo import GameRepo
from app.models.user_point_model import UserPointModel
from app.models.user_result_model import UserResultModel

from app.constants.states import States as S
from loguru import logger
# сервис работы с юзер-поинтами: 
# получить, создать, обновить юзер поинт
class UserPointsService:
    def __init__(self):
        self.repo = UserPointsRepo()
        self.game_repo = GameRepo()
    
    # получим или создадим, если еще нет
    async def get_or_create_user_point(self, user_id: int, point_id: int, game_id:int, 
                                       point_score_take: int, max_attempts:int, 
                                       required_points:dict[str, str])-> tuple[UserPointModel, bool]:
        user_point = await self.get_user_point(user_id, point_id, game_id)
        if user_point:
            return user_point, True                       
        is_available = await self.is_user_point_available(user_id,  game_id, required_points)
        if not is_available:
            return None, False    
        await self.create_user_point(user_id, point_id, game_id,point_score_take, max_attempts )
        user_point = await self.get_user_point(user_id, point_id, game_id)
        user_point.is_taken = False
        return user_point, True

    # проверим юзер поинт на эвейлбл
    # получим данные по юзер поинтс       
    async def is_user_point_available(self, user_id: int, game_id:int, required_points:dict[str, str])-> bool:        
        # проверяем , если в юзер поинтс есть хотя бы одна запись по точке - она считается открытой для доступности        
        if not required_points:
            return True
        required_codes = list(required_points.keys())
        code_to_id = await self.game_repo.get_point_ids_by_codes(game_id, required_codes)
        logger.info(code_to_id)
        required_ids: list[int] = [
            code_to_id[code]
            for code in required_codes
            if code in code_to_id
            ]
        solved_count = await self.repo.get_points_from_list(user_id, game_id, required_ids, S.USER_POINT_ACTIVATED)
        logger.info(solved_count)
        logger.info(len(required_ids))
        if solved_count == len(required_ids):
            return True
        return False

    # получим данные по юзер поинтс       
    async def get_user_point(self, user_id: int, point_id: int, game_id:int)-> Optional[UserPointModel]:        
        user_point = await self.repo.get_user_point(user_id, point_id, game_id)
        if not user_point:
            return None
        return UserPointModel(
            user_id = user_id,    
            point_id = point_id,
            game_id = game_id,
            user_point_state = user_point["user_point_state"],
            user_point_score = user_point["user_point_score"],
            attempts_left = user_point["attempts_left"],
            data_for_approve = user_point["data_for_approve"],
            is_taken = True            
        )


    
    # создадим запись по юзер поинтс
    async def create_user_point(self, user_id: int, point_id: int, game_id: int, point_score_take: int, max_attempts:int):        
        await self.repo.create_user_point(user_id, point_id, game_id, point_score_take, max_attempts)

    # обновим юзер поинт статус и баллы
    async def update_user_point_state(self, user_id: int, point_id: int, game_id: int,
                                   state: str, point_score:int, data_for_approve:str):
        await self.repo.upsert_user_point( user_id = user_id, 
                                          point_id = point_id, 
                                          game_id = game_id,
                                          state = state,
                                          point_score = point_score, 
                                          data_for_approve = data_for_approve) 
        
    # обновим юзер поинт - количество попыток    
    async def update_user_point_attempts_left(self, user_id: int, point_id: int, game_id: int) -> int:
        # надо проверить сначала, сколько у него по этой точке попыток осталось 
        # дальше считаем минус один 
        # если получаем 0, то надо и статус юзерпоинта зафейлить, 
        # а если не 0, то только попытки уменьшить
        # на выход отдаем количество оставшихся попыток

        left_attemts = 0

        user_point = await self.get_user_point(user_id, point_id, game_id)
        if not user_point:
            left_attemts = -1
            return left_attemts
        
        left_attemts = user_point.attempts_left - 1

        if left_attemts <= 0:
            await self.repo.upsert_user_point( user_id = user_id, 
                                            point_id = point_id, 
                                            game_id = game_id,
                                            state = S.USER_POINT_FAILED,
                                            attempts_left = left_attemts) 
        else:
            await self.repo.upsert_user_point( user_id = user_id, 
                                            point_id = point_id, 
                                            game_id = game_id,
                                            attempts_left = left_attemts)             
        return left_attemts
        

    # получим результаты
    async def get_user_results(self, user_id: int, game_id: int) -> Optional[UserResultModel]:          
        user_result = await self.repo.get_user_result(user_id, game_id)
        if not user_result:
            return None
        return UserResultModel(
            user_id = user_id,                
            game_id = game_id,
            activated_points = user_result["activated_points"],
            pending_points = user_result["pending_points"],
            solved_points = user_result["solved_points"],
            failed_points = user_result["failed_points"],
            total_points = user_result["total_points"],
            total_score = user_result["total_score"]
        )