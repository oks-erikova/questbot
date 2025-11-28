from typing import Optional, Any
from datetime import datetime
from asyncpg.exceptions import UniqueViolationError

from asyncpg import Record
from app.db.connection import get_db_pool


class UsersRepo:

    # получить пользователя из БД по tg id
    async def get_user(self, user_id: int) -> Optional[Record]:
        pool = get_db_pool()
        return await pool.fetchrow(
            """
            SELECT
                u.user_id,
                u.tg_username,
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
            user_id, tg_username, user_id
            )
                   

    # обновить никнейм юзера    
    async def update_nickname(self, user_id: int, nickname: str)-> bool:
        pool = get_db_pool()
        # попробуем сменить ник и отловим ошибку, если она будет 
        try:
            await pool.execute(
            """
            UPDATE users
            SET user_nickname=$2, updated_at=now()
            WHERE user_id=$1
            """,
            user_id, nickname
            )
        except UniqueViolationError:
            return False  # если не получилось. вернем фолс
        # если получилось. вернем тру
        return True

    # установить статус юзера
    async def set_state(self, user_id: int, state: str,
                        point_id: Optional[int] = None,
                        expires_at: Optional[datetime] = None):
        pool = get_db_pool()
        await pool.execute(
            """
            UPDATE users
            SET user_state=$2,
                state_point_id=$3,
                state_expires_at=$4,
                updated_at=now()
            WHERE user_id=$1
            """,
            user_id, state, point_id, expires_at
        )

    # изменить состояние пользоваля в рамках игры
    async def upsert_state(
        self,
        user_id: int,
        game_id: int,
        user_state: str,
        fail_attempt: int | None,
        state_point_id: int | None = None,
        state_expires_at: datetime | None = None,        
    ) -> None:
        pool = get_db_pool()
        await pool.execute(
            """
            INSERT INTO user_games (
                user_id,
                game_id,
                user_state,
                state_point_id,
                state_expires_at,
                fail_attempt
            )
            VALUES ($1, $2, $3, $4, $5, $6)
            ON CONFLICT (user_id, game_id) DO UPDATE
            SET user_state       = EXCLUDED.user_state,
                state_point_id   = EXCLUDED.state_point_id,
                state_expires_at = EXCLUDED.state_expires_at,
                fail_attempt = EXCLUDED.fail_attempt,
                updated_at       = now()
            """,
            user_id,
            game_id,
            user_state,
            fail_attempt,
            state_point_id,
            state_expires_at,
        )