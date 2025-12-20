from typing import Optional, Any, List
from datetime import datetime
from asyncpg.exceptions import UniqueViolationError

from asyncpg import Record
from app.db.connection import get_db_pool

# запросы по пользователю и его состоянию в рамках игры
# таблички user И user_games
class UsersRepo:

    # получить пользователя со всеми данными по tg id
    async def get_user(self, user_id: int) -> Optional[Record]:
        pool = get_db_pool()
        return await pool.fetchrow(
            """
            SELECT
                u.user_id,
                u.tg_username,
                u.user_role,
                u.user_nickname,
                u.current_game_id,
                ug.user_state,
                ug.state_point_id,
                ug.state_expires_at,
                ug.fail_attempts                            
            FROM users u
            LEFT JOIN user_games ug
                ON ug.user_id = u.user_id
                AND ug.game_id = u.current_game_id
            WHERE u.user_id = $1
            """,
            user_id
        )
    
    # создаем пользователя с ником. равным тг айди
    async def create_user(self, user_id: int, tg_username: str):
        pool = get_db_pool()
        # создадим нового пользователя 
        await pool.execute(
            """
            INSERT INTO users(user_id, tg_username, user_nickname)
            VALUES ($1, $2, $3)
            ON CONFLICT (user_id) DO NOTHING
            """,
            user_id, tg_username, f"id{user_id}"
            )                   

    # обновить никнейм юзера    
    async def update_user_nickname(self, user_id: int, nickname: str)-> bool:
        pool = get_db_pool()
        # попробуем сменить ник и отловим ошибку, если она будет 
        try:
            await pool.execute(
            """
            UPDATE users
            SET user_nickname=$2, 
            updated_at=now()
            WHERE user_id=$1
            """,
            user_id, nickname
            )
        except UniqueViolationError:
            return False  # если не получилось. вернем фолс
        # если получилось. вернем тру
        return True    

    # обновить текущую игру     
    async def update_user_current_game(self, user_id: int, game_id: int)-> bool:
        pool = get_db_pool()
        # попробуем сменить игру и отловим ошибку, если она будет 
        try:
            await pool.execute(
            """
            UPDATE users
            SET current_game_id=$2, 
            updated_at=now()
            WHERE user_id=$1
            """,
            user_id, game_id
            )
        except UniqueViolationError:
            return False  # если не получилось. вернем фолс
        # если получилось. вернем тру
        return True    

    # изменить статус пользоваля в рамках игры
    async def upsert_user_game(
        self,
        user_id: int,
        game_id: int ,
        user_state: str | None = None,
        fail_attempt: int | None = 0,
        state_point_id: int | None = None,
        state_expires_at: datetime | None = None        
    ) -> None:
        pool = get_db_pool()
        await pool.execute(
            """
            INSERT INTO user_games (
                user_id,
                game_id,                                  
                state_point_id,
                state_expires_at                
            )
            VALUES ($1, $2, $5, $6)
            ON CONFLICT (user_id, game_id) DO UPDATE
            SET user_state       = COALESCE($3, user_games.user_state),
                fail_attempts = user_games.fail_attempts + $4,                
                state_point_id   = EXCLUDED.state_point_id,
                state_expires_at = EXCLUDED.state_expires_at,                
                updated_at       = now()
            """,
            user_id,
            game_id,
            user_state,
            fail_attempt,
            state_point_id,
            state_expires_at,
        )

    # получить список юзеров по игре
    async def list_user_ids(self, game_id: int) -> List[int]:
        pool = get_db_pool()
        rows = await pool.fetch(
            "SELECT user_id FROM user_games WHERE game_id = $1",
            game_id
        )
        return [int(r["user_id"]) for r in rows]