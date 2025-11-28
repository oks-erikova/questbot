from datetime import datetime, timedelta, timezone

#from app.db.repositories.game_repo import GameRepo
from app.db.repositories.points_repo import PointsRepo
#from app.db.repositories.user_points_repo import UserPointsRepo
#from app.db.repositories.scores_repo import ScoresRepo
#from app.db.repositories.submissions_repo import SubmissionsRepo
from app.services.users import UsersService
from app.services.submission import SubmissionService
from app.services.user_points import UserPointsService

from app.constants.points_types import PointsTypes as PT
from app.constants.states import States as S

class PointsService:
    def __init__(self):
        #self.game_repo = GameRepo()
        self.points_repo = PointsRepo()
        #self.user_points_repo = UserPointsRepo()
        #self.scores_repo = ScoresRepo()
        #self.submissions_repo = SubmissionsRepo()
        self.users_service = UsersService()
        self.submission_service = SubmissionService()
        self.users_points_service = UserPointsService()

    # обработчик свободного ввода (когда статус свободен)
    async def handle_code_free(self, user, text: str, current_game_id: int):
        user_id = user["user_id"] 
        code = text.strip()        

        # сначала проверим, есть ли точчка с таким кодом
        point = await self.points_repo.get_by_code(code, current_game_id)
        
        # если точки с таким кодом нет, то фиксируем попытку и выходим 
        if not point:
            await self.submission_service.add_submission(user_id, None, PT.POINT_TYPE_TEXT, 
                                                         code, current_game_id, False)
            await self.users_service.add_fail_attempt(user_id, current_game_id)            
            return {"type": "not_found", "text": "Такой точки не существует. Проверь и попробуй ещё раз."}


        # проверим , брал ли точку, 
        # если брал, то проверяем количество попыток и статус
        # если количество попыток закончилось или он уже полностью взял - на выход
        # если простая точка - просто берем ее
        # если точка тест, задание, фото или кодовое слово, то отрабатываем по этому сценарию

        

        #данные точки
        point_id = point["point_id"]
        point_type = point["point_type"]

        # добавим в сабмишн
        await self.submission_service.add_submission(user_id, point_id, PT.POINT_TYPE_TEXT, 
                                                         code, current_game_id, True)

        # если каким-то чудом ввели код от точки кодового слова, выходим
        if point_type == PT.POINT_TYPE_CODEWORD:
            return {"type": "wrong_flow", "text": "Кодовое слово вводится через меню /codeword."}

        # получим данные (создадим, если еще не брал)
        user_point = await self.get_or_create_user_points.get(user_id, point_id)

        # если точка была провалена
        if user_point and user_point["user_point_state"] == S.USER_POINT_FAILED:            
            return {"type": "already_failed", "text": "По этой точке больше ответы не принимаются"}
        
        # если точка была успешно взята
        if user_point and user_point["user_point_state"] == S.USER_POINT_SOLVED:            
            return {"type": "already_solved ", "text": "Вы уже брали эту точку"}

        # если точка ждет подтверждения
        if user_point and user_point["user_point_state"] == S.USER_POINT_PENDING_APPROVE:            
            return {"type": "pending_approve ", "text": "Ожидайте подтверждения модератором"}
        
        # если была проставя точка, которую взяли и активировали
        if user_point and user_point["user_point_state"] == S.USER_POINT_ACTIVATED and point_type == PT.POINT_TYPE_SIMPLE:      
            # проставим, что она выполнена
            await self.users_points_service.update(user, point, current_game_id)
            # отдадим ответ 
            return {"type": "ok", "text": point["success_text"] or "Точка засчитана!"}
        
        # если это точка тест, задание или фото и она активирована
        if (user_point 
            and user_point["user_point_state"] == S.USER_POINT_ACTIVATED 
            and point_type in (PT.POINT_TYPE_TEST, PT.POINT_TYPE_TASK, PT.POINT_TYPE_PHOTO)
        ):
            # вернем инфо об этом, чтобы дальше выдать предложение о прохождении задания
            return {"type": point_type , 
                    "text": point["success_text"] or "Точка засчитана!"}
              

        return {"type": "error", "text": "Неизвестный тип точки."}

    # для выдачи менюшки играть или не играть
    async def show_inline(self, user, point, game_id: int):
        user_id = user["user_id"]
        point_id = point["point_id"]

        # создать user_points solved
        await self.user_points_repo.create_if_not_exists(
            user_id, point_id, "solved", point["max_attempts"], game_id
        )

    async def _handle_simple(self, user, point, game_id: int):
        user_id = user["user_id"]
        point_id = point["point_id"]

        # создать user_points solved
        await self.user_points_repo.create_if_not_exists(
            user_id, point_id, "solved", point["max_attempts"], game_id
        )
        await self.user_points_repo.update(user_id, point_id, state="solved",
                                           last_attempt_at=datetime.now(timezone.utc))

        # начислить score_take (+ accepted_points = 1)
        await self.scores_repo.add(user_id, game_id, point["score_take"], 1)

        # зафиксировать ввод
        await self.submissions_repo.add_text(user_id, point_id, point["point_code"], True, game_id)

        return {"type": "ok", "text": point["success_text"] or "Точка засчитана!"}

    async def _handle_test_task(self, user, point, game_id: int):
        user_id = user["user_id"]
        point_id = point["point_id"]

        attempts = point["max_attempts"]
        ttl_sec = point["wait_ttl_sec"]

        await self.user_points_repo.create_if_not_exists(
            user_id, point_id, "waiting", attempts, game_id
        )
        await self.user_points_repo.update(user_id, point_id, state="waiting",
                                           last_attempt_at=datetime.now(timezone.utc))

        # начисляем score_take (без accepted_points пока)
        await self.scores_repo.add(user_id, game_id, point["score_take"], 0)

        # переводим пользователя в ожидание ответа
        expires = datetime.now(timezone.utc) + timedelta(seconds=ttl_sec)
        await self.users_service.repo.set_state(
            user_id, "waiting_answer", point_id, expires
        )

        # фиксируем ввод кода
        await self.submissions_repo.add_text(user_id, point_id, point["point_code"], None, game_id)

        return {"type": "wait_answer", "text": point["question_text"] or "Ответь на задание."}

    async def _handle_photo(self, user, point, game_id: int):
        user_id = user["user_id"]
        point_id = point["point_id"]

        attempts = point["max_attempts"]
        ttl_sec = point["wait_ttl_sec"]

        await self.user_points_repo.create_if_not_exists(
            user_id, point_id, "waiting", attempts, game_id
        )
        await self.user_points_repo.update(user_id, point_id, state="waiting",
                                           last_attempt_at=datetime.now(timezone.utc))

        await self.scores_repo.add(user_id, game_id, point["score_take"], 0)

        expires = datetime.now(timezone.utc) + timedelta(seconds=ttl_sec)
        await self.users_service.repo.set_state(
            user_id, "waiting_photo", point_id, expires
        )

        await self.submissions_repo.add_text(user_id, point_id, point["point_code"], None, game_id)

        return {"type": "wait_photo", "text": point["question_text"] or "Пришли фото для этой точки."}
    
    async def handle_answer(self, user, text: str):
        user_id = user["user_id"]
        point_id = user["state_point_id"]

        game = await self.game_repo.get_active_game()
        if not game:
            await self.users_service.repo.clear_state(user_id)
            return {"type":"game_inactive", "text":"Игра неактивна."}
        game_id = game["game_id"]

        point = await self.points_repo.get_by_id(point_id)
        up = await self.user_points_repo.get(user_id, point_id)

        if not point or not up:
            await self.users_service.repo.clear_state(user_id)
            return {"type":"error", "text":"Точка не найдена, сбрасываю ожидание."}

        answer = text.strip()
        attempts_left = up["attempts_left"]

        # попытка
        attempts_left -= 1
        await self.user_points_repo.update(
            user_id, point_id,
            attempts_left=attempts_left,
            last_attempt_at=datetime.now(timezone.utc)
        )

        # проверка ответа
        is_correct = (answer.lower() == (point["correct_answer"] or "").lower())

        await self.submissions_repo.add_text(
            user_id, point_id, answer, is_correct, game_id
        )

        if is_correct:
            # solved
            await self.user_points_repo.update(user_id, point_id, state="solved")
            await self.scores_repo.add(user_id, game_id, point["score_solve"], 1)
            await self.users_service.repo.clear_state(user_id)
            return {"type":"ok", "text": point["success_text"] or "Верно!"}

        # неверно
        if attempts_left > 0:
            # остаёмся waiting_answer, TTL уже стоит, middleware его обслужит
            return {
                "type":"wrong_try",
                "text": (point["fail_text"] or "Неверно.") + f" Осталось попыток: {attempts_left}"
            }

        # попытки кончились -> failed
        await self.user_points_repo.update(user_id, point_id, state="failed")
        await self.users_service.repo.clear_state(user_id)
        return {"type":"failed", "text": point["fail_text"] or "Попытки закончились."}
    
    async def handle_photo(self, user, file_id: str):
        user_id = user["user_id"]
        point_id = user["state_point_id"]

        game = await self.game_repo.get_active_game()
        if not game:
            await self.users_service.repo.clear_state(user_id)
            return {"type":"game_inactive","text":"Игра неактивна."}
        game_id = game["game_id"]

        point = await self.points_repo.get_by_id(point_id)
        up = await self.user_points_repo.get(user_id, point_id)

        if not point or not up:
            await self.users_service.repo.clear_state(user_id)
            return {"type":"error","text":"Точка не найдена, сброс ожидания."}

        await self.submissions_repo.add_photo(user_id, point_id, file_id, game_id)

        await self.user_points_repo.update(user_id, point_id, state="pending_approve")
        await self.users_service.repo.clear_state(user_id)

        return {"type":"pending","text":"Фото принято. Ждём подтверждения админом."}