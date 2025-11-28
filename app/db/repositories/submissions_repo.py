from app.db.connection import get_db_pool

from app.constants.points_types import PointsTypes as PT

class SubmissionsRepo:
    
    # запишем в табличку сабмишнов запись
    async def add_submission(self, user_id: int, point_id: int, submission_type: PT, 
                             submission_content: str, game_id: int, is_correct:bool):
        pool = get_db_pool()
        await pool.execute(
            """
            INSERT INTO submissions(user_id, point_id, submission_type, submission_content, game_id, is_correct)
            VALUES ($1, $2, '$3, $4, $5, $6)
            """,
            user_id, point_id, submission_type, submission_content, game_id, is_correct
        )
    
    
    async def add_text(self, user_id: int, point_id: int, text: str,
                       is_correct: bool | None, game_id: int):
        pool = get_db_pool()
        await pool.execute(
            """
            INSERT INTO submissions(user_id, point_id, submission_type, submission_content, is_correct, game_id)
            VALUES ($1, $2, 'text', $3, $4, $5)
            """,
            user_id, point_id, text, is_correct, game_id
        )

    async def add_photo(self, user_id: int, point_id: int, file_id: str, game_id: int):
        pool = get_db_pool()
        await pool.execute(
            """
            INSERT INTO submissions(user_id, point_id, submission_type, submission_content, is_correct, game_id)
            VALUES ($1, $2, 'photo', $3, NULL, $4)
            """,
            user_id, point_id, file_id, game_id
        )