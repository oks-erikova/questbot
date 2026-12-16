from typing import Optional, Any
from asyncpg import Record
from app.db.connection import get_db_pool

# запросы по игре, и параметрам и точкам - по справочникам без изменений
# таблички game, game_settings и points

class GameRepo:

    # получим игру по ID
    async def get_game(self, game_id: int) -> Optional[Record]:
        pool = get_db_pool()
        return await pool.fetchrow(            
            "SELECT * FROM game WHERE game_id=$1",
            game_id
        )
    
    # достанем из базы запись 
    async def get_game_setting(self, game_id: int, key: str) -> Optional[dict[str, Any]]:
        pool = get_db_pool()
        row = await pool.fetchrow(
            """
            SELECT setting_value
            FROM game_settings
            WHERE setting_key=$1 AND game_id=$2
            """,
            key, game_id            
        )
        if not row:
            return None
        return row["setting_value"] 

    
    # найти активную точку по коду
    async def get_point_by_code(self, code: str, game_id: int) -> Optional[Record]:
        pool = get_db_pool()
        return await pool.fetchrow(
            """
            SELECT * FROM points
            WHERE point_code=$1 AND game_id=$2 AND is_active=true
            """,
            code, game_id
        )
    
    # найти активную точку по id
    async def get_point_by_id(self, point_id: int, game_id: int) -> Optional[Record]:
        pool = get_db_pool()
        return await pool.fetchrow(
            """
            SELECT * FROM points
            WHERE point_id=$1 AND game_id=$2 AND is_active=true
            """,
            point_id, game_id
        )


    async def get_point_ids_by_codes(self, game_id: int, codes: list[str]) -> dict[str, int]:
        pool = get_db_pool()
        rows = await pool.fetch(
            """
            SELECT point_code, point_id
            FROM points
            WHERE game_id = $1
            AND point_code = ANY($2::text[])
            """,
            game_id,
            codes,
        )
        # словарь: код -> id
        return {row["point_code"]: row["point_id"] for row in rows}
    
    # активация игры
    async def set_game_status(self, game_id: int, status: str) -> bool:
        pool = get_db_pool()
        row: Optional[Record] = await pool.fetchrow(
            """
            UPDATE game
            SET status = $2,
                start_at = COALESCE(start_at, now())
            WHERE game_id = $1
              AND status <> $2
            RETURNING game_id
            """,
            game_id, status
        )
        return row is not None

    # вывести результаты
    async def get_results_by_game(self, game_id: int) -> list[Record]:
        pool = get_db_pool()
        return await pool.fetch(
            """
            SELECT * FROM user_points
            WHERE game_id=$1 AND is_active=true
            """,
            game_id
        )