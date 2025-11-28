from app.db.repositories.game_repo import GameRepo

class GameService:
    def __init__(self):
        self.repo = GameRepo()
    
    # проверим активность игры
    async def is_game_active(self, game_id: int) -> bool:
        game = await self.repo.get_game(game_id)
        # если игры нет или она не активная        
        if game and game["status"] == "active":
            return True
        return False