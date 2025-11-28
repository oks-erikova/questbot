from typing import Optional
from datetime import datetime
from asyncpg import Record
from app.db.connection import get_db_pool

# запросы по связке юзер-поинт 
# табличка user_points
class UserPointsRepo:
    
    # получаем юзерпоинт
    async def get_user_point(self, user_id: int, point_id: int, game_id:int) -> Optional[Record]:
        pool = get_db_pool()
        return await pool.fetchrow(
            """
            SELECT * 
            FROM user_points 
            WHERE user_id=$1 AND point_id=$2 and game_id=$3"
            """,
            user_id, point_id, game_id
        )

    # создаем юзерпоинт
    async def create_user_point(self, user_id: int, point_id: int,
                                   state: str, attempts_left: int,
                                   point_score:int, game_id: int):
        pool = get_db_pool()
        await pool.execute(
            """
            INSERT INTO user_points(user_id, point_id, user_point_state, user_point_score, attempts_left, game_id)
            VALUES ($1, $2, $3, $4, $5, $6)
            ON CONFLICT (user_id, point_id) DO NOTHING
            """,
            user_id, point_id, state, point_score, attempts_left, game_id
        )

    # обновляем юзерпоинт
    async def update_user_point(self, user_id: int, point_id: int, game_id: int,
                     state: str| None,
                     attempts_left: int | None,
                     point_score: int | None):
        pool = get_db_pool()
        await pool.execute(
            """
            UPDATE user_points
            SET user_point_state = COALESCE($4, user_point_state),
                user_point_score  = COALESCE($5, user_point_score),
                attempts_left    = COALESCE($6, attempts_left),
                updated_at =  now()
            WHERE user_id=$1 AND point_id=$2 AND game_id=$3
            """,
            user_id, point_id, game_id, state, point_score, attempts_left
        )