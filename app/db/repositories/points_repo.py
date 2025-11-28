from typing import Optional
from asyncpg import Record
from app.db.connection import get_db_pool

class PointsRepo:
    
    # найти точку по коду
    async def get_by_code(self, code: str, game_id: int) -> Optional[Record]:
        pool = get_db_pool()
        return await pool.fetchrow(
            """
            SELECT * FROM points
            WHERE point_code=$1 AND game_id=$2 AND is_active=true
            """,
            code, game_id
        )
    #
    async def get_by_id(self, point_id: int) -> Optional[Record]:
        pool = get_db_pool()
        return await pool.fetchrow(
            "SELECT * FROM points WHERE point_id=$1",
            point_id
        )