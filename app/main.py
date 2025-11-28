import asyncio

from loguru import logger

from app.config import Settings
from app.utils.logging import setup_logging
from app.db.connection import init_db_pool, close_db_pool
from app.bot_factory import create_bot_and_dispatcher


async def main():
    # 1. Настройки
    settings = Settings.from_env()

    # 2. Логирование
    setup_logging(settings.log_level)    
    logger.info("Запуск бота...")

    # 3. Подключение к БД
    logger.info("Инициализация подключения к БД...")
    await init_db_pool(settings.database_url)
    logger.info("Пул БД инициализирован")

    # 4. Создаём бота и диспетчер
    bot, dp = create_bot_and_dispatcher(settings)

    # 5. Запускаем polling
    try:
        logger.info("Старт polling")
        await dp.start_polling(bot)
    finally:
        logger.info("Остановка бота, закрываем пул БД...")
        await close_db_pool()
        logger.info("Бот корректно остановлен.")


if __name__ == "__main__":
    asyncio.run(main())