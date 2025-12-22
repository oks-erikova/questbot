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
        is_available = await self.is_user_point_available(user_id,  game_id, required_points, 0.5)
        if not is_available:
            return None, False    
        await self.create_user_point(user_id, point_id, game_id,point_score_take, max_attempts )
        user_point = await self.get_user_point(user_id, point_id, game_id)
        user_point.is_taken = False
        return user_point, True

    # проверим юзер поинт на эвейлбл
    # получим данные по юзер поинтс       
    async def is_user_point_available(self, user_id: int, game_id:int, 
                                      required_points:dict[str, list[str]], ratio: int)-> bool:        
        # проверяем , если в юзер поинтс есть хотя бы одна запись по точке - она считается открытой для доступности        
        # mode ="ALL" (все буквы) mode="RATIO", ratio=0.7 (70%)
        if not required_points:
            return True
        
        # все коды из всех букв
        all_codes: list[str] = [
            code
            for codes in required_points.values()
            for code in codes
        ]
        code_to_id = await self.game_repo.get_point_ids_by_codes(game_id, all_codes)
        
        # смаппим поинт айди и букву
        point_id_to_letter: dict[int, str] = {}

        for letter, codes in required_points.items():
            for code in codes:
                point_id = code_to_id.get(code)
                if point_id:
                    point_id_to_letter[point_id] = letter
        
        # добавим список доспустимых поинт айди 
        required_point_ids = list(point_id_to_letter.keys())
        if not required_point_ids:
            # все коды битые → точка никогда не доступна
            return False

        # добавить получение взятых букв
        taken_point_ids = await self.repo.get_user_taken_point_ids(
            user_id,
            game_id,
            required_point_ids,
        )

        taken_letters: set[str] = {
            point_id_to_letter[pid]
            for pid in taken_point_ids
            if pid in point_id_to_letter
        }

        required_letters: set[str] = set(required_points.keys())

        if ratio == 1:
         return taken_letters.issuperset(required_letters)

        if ratio < 1:
            from math import ceil
            return len(taken_letters) >= ceil(len(required_letters) * ratio)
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
        # количество попыток не должно меняться, поэтому надо найти сколько сейчас, столько же передать
        user_point = await self.get_user_point(user_id, point_id, game_id)
        await self.repo.upsert_user_point( user_id = user_id, 
                                          point_id = point_id, 
                                          game_id = game_id,
                                          state = state,
                                          point_score = point_score, 
                                          attempts_left = user_point.attempts_left,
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