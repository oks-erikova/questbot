from app.db.repositories.submissions_repo import SubmissionRepo

from app.constants.points_types import PointsTypes as PT

class SubmissionService:
    def __init__(self):
        self.repo = SubmissionRepo()

    # зафиксировать в сабмишн действие пользователя        
    async def add_submission(self, user_id: int, point_id: int, 
                             submission_type: PT, submission_content: str, game_id: int, is_correct: bool ):
        return await self.repo.add_submission(user_id, point_id, submission_type, 
                                              submission_content, game_id, is_correct) 