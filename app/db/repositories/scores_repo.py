from typing import Optional
from asyncpg import Record
from app.db.connection import get_db_pool

class ScoresRepo:
    async def ensure(self, user_id: int, game_id: int):
        pool = get_db_pool()
        await pool.execute(
            """
            INSERT INTO scores(user_id, total_score, accepted_points, game_id)
            VALUES ($1, 0, 0, $2)
            ON CONFLICT (user_id) DO NOTHING
            """,
            user_id, game_id
        )

    async def add(self, user_id: int, game_id: int, score_delta: int, points_delta: int = 0):
        pool = get_db_pool()
        await self.ensure(user_id, game_id)
        await pool.execute(
            """
            UPDATE scores
            SET total_score = total_score + $3,
                accepted_points = accepted_points + $4,
                updated_at = now()
            WHERE user_id=$1 AND game_id=$2
            """,
            user_id, game_id, score_delta, points_delta
        )