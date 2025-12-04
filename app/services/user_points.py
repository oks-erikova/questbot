from typing import Optional
from asyncpg import Record

from app.db.repositories.user_points_repo import UserPointsRepo
from app.models.user_point_model import UserPointModel

from app.constants.states import States as S

# сервис работы с юзер-поинтами: 
# получить, создать, обновить юзер поинт
class UserPointsService:
    def __init__(self):
        self.repo = UserPointsRepo()
    
    # получим или создадим, если еще нет
    async def get_or_create_user_point(self, user_id: int, point_id: int, game_id:int, 
                                       point_score_take: int, max_attempts:int)-> tuple[UserPointModel, bool]:
        user_point = await self.get_user_point(user_id, point_id, game_id)
        if user_point:
            return user_point, True                       
        is_available = self.is_user_point_available(user_id, point_id, game_id)
        if not is_available:
            return None, False    
        await self.create_user_point(user_id, point_id, game_id,point_score_take, max_attempts )
        user_point = await self.get_user_point(user_id, point_id, game_id)
        return user_point, True

    # проверим юзер поинт на эвейлбл
    # получим данные по юзер поинтс       
    async def is_user_point_available(self, user_id: int, point_id: int, game_id:int)-> bool:        
        # надо будет переделать, определять, можем ли мы взять эту точку - взяты ли другие обязательные для нее
        return True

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
        print ("create_user_point")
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
    async def update_user_point_attempts_left(self, user_id: int, point_id: int, game_id: int,
                                   attempts_left: int) -> int:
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
        