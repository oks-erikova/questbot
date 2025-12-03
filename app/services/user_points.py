from typing import Optional
from asyncpg import Record

from app.db.repositories.user_points_repo import UserPointsRepo

# сервис работы с юзер-поинтами: 
# получить, создать, обновить юзер поинт
class UserPointsService:
    def __init__(self):
        self.repo = UserPointsRepo()
    
    # получим или создадим, если еще нет
    async def get_or_create_user_point(self, user_id: int, point_id: int, game_id:int, 
                                       point_score_take: int, max_attempts:int)-> tuple[Record, bool]:
        user_point = await self.get_user_point(user_id, point_id, game_id)
        if user_point:
            return user_point, True, True                

        # надо будет переделать, определять, можем ли мы взять эту точку - взяты ли другие обязательные для нее
        is_available = True
        if not is_available:
            return None, False, False    
        await self.create_user_point(user_id, point_id, game_id,point_score_take, max_attempts )
        user_point = await self.get_user_point(user_id, point_id, game_id)
        return user_point, False, True


    # получим данные по юзер поинтс       
    async def get_user_point(self, user_id: int, point_id: int, game_id:int)-> Optional[Record]:
        print ("get_user_point")
        print(user_id)
        print(point_id)
        print(game_id)
        return await self.repo.get_user_point(user_id, point_id, game_id)
    
    # создадим запись по юзер поинтс
    async def create_user_point(self, user_id: int, point_id: int, game_id: int, point_score_take: int, max_attempts:int):
        print ("create_user_point")
        await self.repo.create_user_point(user_id, point_id, game_id, point_score_take, max_attempts)

    # обновим юзер поинт статус и баллы
    async def update_user_point_state(self, user_id: int, point_id: int, game_id: int,
                                   state: str, point_score:int):
        await self.repo.upsert_user_point( user_id = user_id, 
                                          point_id = point_id, 
                                          game_id = game_id,
                                          state = state,
                                          point_score = point_score) 
        
    # обновим юзер поинт - количество попыток    
    async def update_user_point_attempts_left(self, user_id: int, point_id: int, game_id: int,
                                   attempts_left: int):
        await self.repo.upsert_user_point( user_id = user_id, 
                                          point_id = point_id, 
                                          game_id = game_id,
                                          attempts_left = attempts_left) 
        