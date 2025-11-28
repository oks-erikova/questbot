from typing import Optional
from asyncpg import Record
from app.db.connection import get_db_pool

class GameRepo:

    # получим игру по ID
    async def get_game(self, game_id: int) -> Optional[Record]:
        pool = get_db_pool()
        return await pool.fetchrow(            
            "SELECT * FROM game WHERE game_id=$1",
            game_id
        )