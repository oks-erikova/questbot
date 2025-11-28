from app.db.connection import get_db_pool

from app.constants.points_types import PointsTypes as PT

# запросы для сабмишнов - табличка submissions
class SubmissionsRepo:
    
    # запишем в табличку сабмишнов запись
    async def add_submission(self, user_id: int, point_id: int, submission_type: PT, 
                             submission_content: str, game_id: int):
        pool = get_db_pool()
        await pool.execute(
            """
            INSERT INTO submissions(user_id, point_id, game_id, submission_type, submission_content)
            VALUES ($1, $2, '$3, $4, $5)
            """,
            user_id, point_id, game_id, submission_type, submission_content
        )
       