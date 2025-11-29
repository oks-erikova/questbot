from app.db.repositories.submissions_repo import SubmissionsRepo

# сервис для работы с сабмишнами  
class SubmissionService:
    def __init__(self):
        self.repo = SubmissionsRepo()

    # зафиксировать в сабмишн действие пользователя        
    async def add_submission(self, user_id: int, point_id: int, 
                             submission_type: str, submission_content: str, game_id: int):
        return await self.repo.add_submission(user_id, point_id, submission_type, 
                                              submission_content, game_id) 