from typing import Optional
from datetime import datetime
from asyncpg import Record
from app.db.connection import get_db_pool

class UserPointsRepo:
    
    # получаем юзерпоинт
    async def get(self, user_id: int, point_id: int) -> Optional[Record]:
        pool = get_db_pool()
        return await pool.fetchrow(
            "SELECT * FROM user_points WHERE user_id=$1 AND point_id=$2",
            user_id, point_id
        )

    # создаем юзерпоинт
    async def create_if_not_exists(self, user_id: int, point_id: int,
                                   state: str, attempts_left: int,point_score:int, game_id: int):
        pool = get_db_pool()
        await pool.execute(
            """
            INSERT INTO user_points(user_id, point_id, user_point_state, user_point_score, attempts_left, game_id)
            VALUES ($1, $2, $3, $4, $5, $6)
            ON CONFLICT (user_id, point_id) DO NOTHING
            """,
            user_id, point_id, state,point_score, attempts_left, game_id
        )

    # обновляем юзерпоинт
    async def update(self, user_id: int, point_id: int, *,
                     state: Optional[str] = None,
                     attempts_left: Optional[int] = None,
                     last_attempt_at: Optional[datetime] = None):
        pool = get_db_pool()
        await pool.execute(
            """
            UPDATE user_points
            SET user_point_state = COALESCE($3, user_point_state),
                attempts_left    = COALESCE($4, attempts_left),
                last_attempt_at  = COALESCE($5, last_attempt_at),
                created_at = created_at
            WHERE user_id=$1 AND point_id=$2
            """,
            user_id, point_id, state, attempts_left, last_attempt_at
        )