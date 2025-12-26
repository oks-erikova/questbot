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
            ON CONFLICT ON CONSTRAINT user_points_pkey DO NOTHING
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
            ON CONFLICT ON CONSTRAINT user_points_pkey DO UPDATE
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
    async def get_user_taken_point_ids(
        self,
        user_id: int,
        game_id: int,
        point_ids: list[int]
    ) -> list[int]:
        pool = get_db_pool()
        rows = await pool.fetch(
            """
            SELECT DISTINCT point_id
            FROM user_points
            WHERE user_id = $1
                AND game_id = $2
                AND point_id = ANY($3::int[])                
            """,
            user_id, game_id, point_ids
        )
        return [row["point_id"] for row in rows]
    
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
    
    # получить количество ожидающих подтверждения точек
    async def count_pending(self, game_id: int) -> int:
        pool = get_db_pool()
        row = await pool.fetchrow(
            """
            SELECT COUNT(*) AS cnt
            FROM user_points
            WHERE game_id = $1 AND user_point_state = 'pending_approve'
            """,
            game_id
        )
        return int(row["cnt"]) if row else 0

    # получим точку для подтверждения
    async def get_point_for_pending(self, game_id: int) -> Optional[Record]:
        pool = get_db_pool()
        return await pool.fetchrow(
            """
            SELECT
                up.user_id,
                u.user_nickname,             
                up.point_id,
                up.data_for_approve,                
                p.point_type,
                p.score_solve,
                p.question_text
            FROM user_points up
            JOIN users u ON u.user_id = up.user_id
            JOIN points p ON p.point_id = up.point_id AND p.game_id = up.game_id
            WHERE up.game_id = $1
              AND up.user_point_state = 'pending_approve'
            ORDER BY up.updated_at ASC, up.user_id ASC, up.point_id ASC
            LIMIT 1
            """,
            game_id
        )