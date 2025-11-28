from typing import Optional

import asyncpg
import json

_db_pool: Optional[asyncpg.Pool] = None

async def init_db_pool(dsn: str):
    """Создаём пул соединений БД."""
    global _db_pool
    if _db_pool is None:

        async def init_conn(conn: asyncpg.Connection):
            # чтобы json/jsonb приходили dict/list, а не str
            await conn.set_type_codec(
                "json",
                encoder=json.dumps,
                decoder=json.loads,
                schema="pg_catalog",
            )
            await conn.set_type_codec(
                "jsonb",
                encoder=json.dumps,
                decoder=json.loads,
                schema="pg_catalog",
            )

        _db_pool = await asyncpg.create_pool(dsn, init=init_conn)

def get_db_pool() -> asyncpg.Pool:
    """Возвращаем пул (если он уже инициализирован)."""
    if _db_pool is None:
        raise RuntimeError("Пул БД ещё не инициализирован. Вызови init_db_pool() при старте.")
    return _db_pool

async def close_db_pool():
    """Аккуратно закрываем пул при остановке бота."""
    global _db_pool
    if _db_pool is not None:
        await _db_pool.close()
        _db_pool = None