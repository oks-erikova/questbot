import os
from dataclasses import dataclass

from dotenv import load_dotenv

# Загружаем переменные из .env
load_dotenv()

@dataclass
class Settings:
    bot_token: str
    database_url: str
    default_game_id: int
    codeword_point_id: int
    log_level: str = "INFO"       

    @classmethod
    def from_env(cls) -> "Settings":
        bot_token = os.getenv("BOT_TOKEN")
        database_url = os.getenv("DATABASE_URL")        
        default_game_id_raw  = os.getenv("DEFAULT_GAME_ID")
        codeword_point_id_raw  = os.getenv("CODEWORD_POINT_ID")
        log_level = os.getenv("LOG_LEVEL", "INFO")

        if not bot_token:
            raise ValueError("BOT_TOKEN не задан в .env")
        if not database_url:
            raise ValueError("DATABASE_URL не задан в .env")

        try:
            default_game_id = int(default_game_id_raw)
        except ValueError:
            raise ValueError("DEFAULT_GAME_ID должен быть числом")

        try:
            codeword_point_id = int(codeword_point_id_raw)
        except ValueError:
            raise ValueError("CODEWORD_POINT_ID должен быть числом")

        return cls(
            bot_token=bot_token,
            database_url=database_url,            
            default_game_id=default_game_id,
            codeword_point_id=codeword_point_id,
            log_level=log_level,
        )
    
settings = Settings.from_env()