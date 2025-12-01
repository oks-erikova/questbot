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
            WHERE user_id=$1 AND point_id=$2 and game_id=$3
            """,
            user_id, point_id, game_id
        )

    # создаем юзерпоинт
    async def create_user_point(self, user_id: int, point_id: int, game_id: int, 
                                point_score_take: int, max_attempts:int):
        pool = get_db_pool()
        await pool.execute(
            """
            INSERT INTO user_points(user_id, point_id, game_id, user_point_score, attempts_left)
            VALUES ($1, $2, $3, $4, $5)
            ON CONFLICT (user_id, point_id, game_id) DO NOTHING
            """,
            user_id, point_id, game_id, point_score_take, max_attempts
        )

    # изменить статус точки пользоваля в рамках игры
    async def upsert_user_point(
        self,
        user_id: int,
        point_id: int,
        game_id: int,
        state: str | None = None,
        attempts_left: int | None = 0,
        point_score: int | None = None             
    ) -> None:
        pool = get_db_pool()
        await pool.execute(
            """
            INSERT INTO user_points (
                user_id,
                point_id,
                game_id,                  
                attempts_left,
                user_point_score                             
            )
            VALUES ($1, $2, $3, $5, $6)
            ON CONFLICT (user_id, point_id, game_id) DO UPDATE
            SET user_point_state = COALESCE($4, user_points.user_point_state),
                attempts_left = user_points.attempts_left - EXCLUDED.attempts_left,
                user_point_score = CASE
                    WHEN EXCLUDED.user_point_score IS NULL THEN user_points.user_point_score
                    ELSE user_points.user_point_score + EXCLUDED.user_point_score
                END,                                         
                updated_at       = now()
            """,
            user_id,
            point_id,
            game_id,
            state,
            attempts_left,
            point_score
        )