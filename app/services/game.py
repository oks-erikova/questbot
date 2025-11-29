from app.db.repositories.game_repo import GameRepo
from asyncpg import Record
from typing import Optional, Any

from app.constants.states import States as S

# сервис для всех методов работы с игровыми справочниками: 
# получение данных по игре, ее настройкам и получение данных точки
class GameService:
    def __init__(self):
        self.repo = GameRepo()
    
    # проверим активность игры
    async def is_game_active(self, game_id: int) -> bool:
        game = await self.repo.get_game(game_id)
        # если игры нет или она не активная        
        if game and game["status"] == S.GAME_ACTIVE:
            return True
        return False
    
    # получим значение игровой настройки        
    async def get_game_setting(self, game_id: int, key: str) -> Optional[dict[str, Any]]:
        return await self.repo.get_game_setting(game_id, key)

    # получим из настройки игры текст, подставим мета и отдадим
    async def get_game_setting_text(self, game_id: int, key: str, **vars) -> str | None:
        value = await self.get_game_setting(game_id, key)
        if not value:
            return None
        text = value.get("text")
        if not text:
            return None
        return text.format(**vars) # подставим мета
    
    # получить данные по игровой точке
    async def get_point(self, code: str, game_id: int) -> Optional[Record]:                
        return await self.repo.get_point_bycode(code, game_id)
        