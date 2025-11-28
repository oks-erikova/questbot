from typing import Optional, Any
from asyncpg import Record
from app.db.connection import get_db_pool

class GameSettingsRepo:
    # достанем из базы запись 
    async def get(self, game_id: int, key: str) -> Optional[Record]:
        pool = get_db_pool()
        return await pool.fetchrow(
            """
            SELECT setting_value
            FROM game_settings
            WHERE setting_key=$1 AND game_id=$2
            """,
            key, game_id
        )

    # получим значение настройки и вернем его
    async def get_value(self, game_id: int, key: str) -> Optional[dict[str, Any]]:
        row = await self.get(game_id, key)
        if not row:
            return None
        return row["setting_value"]  