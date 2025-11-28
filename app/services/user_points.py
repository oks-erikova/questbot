from app.db.repositories.user_points_repo import UserPointsRepo

from app.constants.points_types import PointsTypes as PT

class UserPointsService:
    def __init__(self):
        self.repo = UserPointsRepo()

    # получим или создадим новую 
    async def get_or_create_user_points(self, user_id: int, point_id: int,
                                   state: str, point_score:int,  attempts_left: int, game_id: int):
        return await self.repo.create_if_not_exists(user_id, point_id)

    # получим данные по юзер поинтс       
    async def get(self, user_id: int, point_id: int):
        return await self.repo.get(user_id, point_id)
    
    # создадим запись 
    async def create(self, user_id: int, point_id: int,
                                   state: str, point_score:int,  attempts_left: int, game_id: int):
        return await self.repo.create_if_not_exists(user_id, point_id)
    
if not user_point:
            await self.users_points_service.create(
            user_id, point_id, S.USER_POINT_ACTIVATED, point["score_take"], point["max_attempts"], current_game_id)


    # обновим запись
    async def update(self, user_id: int, point_id: int,
                                   state: str, point_score:int,  attempts_left: int, game_id: int):
        return await self.repo.update(user_id, point_id)