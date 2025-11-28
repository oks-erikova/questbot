from app.db.repositories.game_settings_repo import GameSettingsRepo

class GameSettingsService:
    def __init__(self):
        self.repo = GameSettingsRepo()

    # получим текст настройки 
    async def get_text(self, game_id: int, key: str, **vars) -> str | None:
        value = await self.repo.get_value(game_id, key)
        if not value:
            return None
        text = value.get("text")
        if not text:
            return None
        return text.format(**vars) # подставим мета