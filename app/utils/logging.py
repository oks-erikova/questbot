import sys
from loguru import logger


def setup_logging(level: str = "INFO"):
    """Базовая настройка loguru."""
    logger.remove()  # убираем дефолтные хендлеры
    logger.add(sys.stderr, level=level)
    # можно добавить лог в файл, если понадобится
    return logger