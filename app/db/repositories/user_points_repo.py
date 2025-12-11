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
        data_for_approve: str | None = None,
        attempts_left: int | None = 0,
        point_score: int | None = 0             
    ) -> None:
        pool = get_db_pool()
        await pool.execute(
            """
            INSERT INTO user_points (
                user_id,
                point_id,
                game_id,   
                data_for_approve,               
                attempts_left,
                user_point_score                             
            )
            VALUES ($1, $2, $3, $7, $5, $6)
            ON CONFLICT (user_id, point_id, game_id) DO UPDATE
            SET user_point_state = COALESCE($4, user_points.user_point_state),
                data_for_approve = COALESCE($7, user_points.data_for_approve),
                attempts_left = COALESCE(EXCLUDED.attempts_left, user_points.attempts_left),
                user_point_score = user_points.user_point_score + EXCLUDED.user_point_score,                                         
                updated_at       = now()
            """,
            user_id,
            point_id,
            game_id,
            state,
            attempts_left,
            point_score,
            data_for_approve
        )

    # получаем взятые точки из списка 
    async def get_points_from_list(
        self,
        user_id: int,
        game_id: int,
        required_ids: list[int],
        user_point_state: str
    ) -> int:
        pool = get_db_pool()
        return await pool.fetchval(
            """
            SELECT COUNT(DISTINCT point_id)
            FROM user_points
            WHERE user_id = $1
            AND game_id = $2    
            AND user_point_state = $4
            AND point_id = ANY($3::int[]);
            """,
            user_id, game_id, required_ids,user_point_state
        )
    
    # получить результаты по пользователю
    async def get_user_result(self, user_id: int, game_id: int) -> Optional[Record]:
        pool = get_db_pool()
        return await pool.fetchrow(
            """
            select
                COUNT(*) FILTER (WHERE user_point_state = 'activated') AS activated_points,
                COUNT(*) FILTER (WHERE user_point_state = 'pending_approve') AS pending_points,
                COUNT(*) FILTER (WHERE user_point_state = 'solved') AS solved_points,
                COUNT(*) FILTER (WHERE user_point_state = 'failed') AS failed_points,
                COUNT(*) AS total_points,
                COALESCE(SUM(user_point_score), 0) AS total_score
            from user_points
            where user_id = $1
                and game_id = $2            
            """,
            user_id, game_id
        )