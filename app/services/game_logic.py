from datetime import datetime, timedelta, timezone

from app.services.users import UsersService
from app.services.submission import SubmissionService
from app.services.user_points import UserPointsService
from app.services.game import GameService

from app.constants.points_types import PointsTypes as PT
from app.constants.states import States as S
from app.models.user_model import UserModel

from app.constants import messages

from loguru import logger

# сервис для обработки основной логики игры 
class GameLogicService:
    def __init__(self):        
        self.users_service = UsersService()
        self.submission_service = SubmissionService()
        self.users_points_service = UserPointsService()
        self.game_service = GameService()

    # обработчик свободного ввода (когда статус свободен)
    # return вернет три параметра: 
    #       type: тип ответа - покажет, какой результат обработки    #               
    #       point_id       id поинта 
    #       text текст, который показываем пользователю

    async def handle_code_free(self, user_id, code: str, current_game_id: int):

        # сначала проверим, есть ли точчка с таким кодом
        point = await self.game_service.get_point(code, current_game_id)
        
        # если точки с таким кодом нет, то фиксируем попытку и выходим 
        if not point:
            print ("неверный код пишу саб")
            await self.submission_service.add_submission(user_id, None, PT.SUBMISSION_TYPE_TEXT, 
                                                         code, current_game_id)
            await self.users_service.add_fail_attempt(user_id, current_game_id)            
            return {"type": "not_found", 
                    "point_id": None,                     
                    "text": "Такой точки не существует. Проверь и попробуй ещё раз."}


        # проверим , брал ли точку, 
        # если брал, то проверяем количество попыток и статус
        # если количество попыток закончилось или он уже полностью взял - на выход
        # если простая точка - просто берем ее
        # если точка тест, задание, фото или кодовое слово, то отрабатываем по этому сценарию
       
        logger.info(point.point_type)

        # добавим в сабмишн попытку
        await self.submission_service.add_submission(user_id, point.point_id, PT.SUBMISSION_TYPE_TEXT, 
                                                         code, current_game_id)

        # если каким-то чудом ввели код от точки кодового слова, выходим
        if point.point_type == PT.POINT_TYPE_CODEWORD:
            return {"type": "wrong_flow", 
                    "point_id": point.point_id, 
                    "text": "Кодовое слово вводится через меню /codeword."}

        # получим данные - брали ли уже эту точку? 
        # если не брали. создаем , сразу начисляем баллы и ставим количество попыток
        user_point, is_available = await self.users_points_service.get_or_create_user_point(user_id, 
                                                                                        point.point_id, 
                                                                                        current_game_id, 
                                                                                        point.score_take,
                                                                                        point.max_attempts,
                                                                                        point.required_points)
        # если не получили точку и не получилось ее создатЬ, то возвращаем ошибку сразу
        if not user_point and is_available ==True:
            return {"type": "error", 
                    "point_id": point.point_id,
                    "text": "Не получилось сохранить взятие, обратитесь к администратору."}

        # если точка не доступна для взяти
        if not user_point and is_available ==False:
            return {"type": "error", 
                    "point_id": point.point_id,
                    "text": "Точка для вас пока недоступна."}


        # если точка была провалена
        if user_point.is_taken and user_point.user_point_state == S.USER_POINT_FAILED:            
            return {"type": "already_failed", 
                    "point_id": point.point_id,
                    "text": "По этой точке больше ответы не принимаются"}
        
        # если точка уже была успешно взята
        if user_point.is_taken and user_point.user_point_state == S.USER_POINT_SOLVED:            
            return {"type": "already_solved", 
                    "point_id": point.point_id,
                    "text": "Вы уже брали эту точку"}

        # если точка сейчас ждет подтверждения
        if user_point.is_taken and user_point.user_point_state == S.USER_POINT_PENDING_APPROVE:            
            return {"type": "pending_approve", 
                    "point_id": point.point_id,
                    "text": "Ожидайте подтверждения модератором"}
        
        logger.info(PT.POINT_TYPE_SIMPLE)
        logger.info(user_point.is_taken)

        # если была проставя точка, которую взяли и активировали, то ее сразу закрываем 
        if not user_point.is_taken and point.point_type == PT.POINT_TYPE_SIMPLE:      
            # проставим, что она выполнена
            logger.info("Это точка симпл")
            await self.users_points_service.update_user_point_state(user_id = user_id, point_id = point.point_id, 
                                                                    game_id = current_game_id,
                                                                    state = S.USER_POINT_SOLVED, point_score = 0, 
                                                                    data_for_approve = None)            
            # отдадим ответ 
            return {"type": "simple_take", 
                    "point_id": point.point_id,
                    "text": "Точка засчитана!"}
        
        logger.info(user_point.user_point_state)
        logger.info(S.USER_POINT_ACTIVATED)

        # если это точка тест, задание или фото, активирована, то по ней вернем ответ с предложением поиграть
        if (user_point.user_point_state == S.USER_POINT_ACTIVATED 
            and point.point_type in (PT.POINT_TYPE_TEST, PT.POINT_TYPE_TASK, PT.POINT_TYPE_PHOTO)
        ):
            logger.info("Это точка тест, таск или фото")
            # вернем инфо об этом, чтобы дальше выдать предложение о прохождении задания
            return {"type": "suggest_task", 
                    "point_id": point.point_id,
                    "text": "Точка задание тест или таск засчитана!"}
              
        return {"type": "error", 
                "point_id": point.point_id,
                "text": "Неизвестный тип точки."}


    # проверка простого ответа (задание)    
    async def check_answer(self, user: UserModel, answer_data: str):
        # у нас есть юзер в статусе "ожидание простого ответа" и ответ 
        # сначала надо получить инфо, по какой точке ждем, получить саму точку
        # проверить, что для ответа по этой точке 
        # и сверить ответ 
        # если ответ ок. то снимаем статус ожидания, начисляем баллы и закрываем точку 
        # если ответ не ок , то снимаем статус ожидания, ставим фейл - попытку 
        # и сразу проверяем, если фейл попытки закончились. то надо фейлить все взятие точки
        answer = answer_data.strip()
        point = await self.game_service.get_point_by_id(user.state_point_id, user.current_game_id)
        if not point:
            return {"type": "error",                     
                    "text": "Такой точки не существует. Проверь и попробуй ещё раз."}
        
        if point.correct_answer == answer and not point.confirmation_required:
            await self.users_service.clear_state(user.user_id, user.current_game_id)
            await self.users_points_service.update_user_point_state(user_id = user.user_id, point_id= point.point_id, 
                                                                    game_id = user.current_game_id, 
                                                                    state = S.USER_POINT_SOLVED, point_score = point.score_solve, 
                                                                    data_for_approve = None)
            return {"type": "solved",                     
                    "text": "Точка засчитана"}
        
        if point.correct_answer != answer:
            # добавить пересчет попыток и сброс на фейлд            
            logger.info ("вошли в неправильный ввод")
            left_attempts = await self.users_points_service.update_user_point_attempts_left(user.user_id, point.point_id, 
                                                                            user.current_game_id, 1)
            logger.info(left_attempts)
            if not left_attempts:
                left_attempts = 0
            logger.info(left_attempts)
            # сбрасыавет статус пользователя 
            await self.users_service.clear_state(user.user_id, user.current_game_id)
            if int(left_attempts) <= 0:
                return {"type": "failed",                     
                        "text": "вы истратили попытки"}
            else:
                return {"type": "solved",                     
                        "text": "неправильно"}

        return {"type": "solved",                     
                "text": "другое"}

    # логика закрытия точки 
    async def close_point(self, user: UserModel, file_id: str):    
    
    
    # обработчик получения фото 
    # сохраним фото, сменим статус 
    async def handle_photo(self, user: UserModel, file_id: str):        
        if user.user_state != S.USER_WAITING_PHOTO:
            return messages.PHOTO_IS_NOT_WAITED
        # добавляем саб
        await self.submission_service.add_submission(user.user_id, user.state_point_id, PT.SUBMISSION_TYPE_PHOTO, 
                                                       file_id, user.current_game_id)  
        # надо добавить. что проверим, надо ли подтверждать 
        
        # ставим статус , что он в ожидании подтверждения фотки
        await self.users_points_service.update_user_point_state(user_id = user.user_id, state_point_id = user.state_point_id, 
                                                                game_id = user.current_game_id, 
                                                                state = S.USER_POINT_PENDING_APPROVE,
                                                                 point_score= 0, data_for_approve = file_id)
        await self.users_service.clear_state(user.user_id, user.current_game_id)
        return {"type": "ok",                     
                "text": "фото принято"}
    

    # логика для понимания, что показать пользователю 
    # если он хочет поиграть в игру
    # возвращаем данные: type text image_url, options
    async def show_game(self, user: UserModel, point_id: int):
        # проверим, что юзер в свободном режиме, иначе он не может играть, пока не закончит прошлое
        if user.user_state != S.USER_FREE:
            return {"type": "not ok",                     
                    "text": "Необходимо сначала выполнить другое задание",
                    "image_url": None, 
                    "options": None}
        
        # получим тип точки, текст задания и варианты ответов для теста
        point = await self.game_service.get_point_by_id(point_id, user.current_game_id)
        if not point:
            return {"type": "not ok",                     
                    "text": "Произошла ошибка при получении данных, обратитесь к администратору",
                    "image_url": None, 
                    "options": None}

        # если точка не таск, задание или фото, то не можем играть, на всякий случай проверяем 
        if point.point_type == PT.POINT_TYPE_SIMPLE:              
            return {"type": "not ok",                     
                    "text": "Для этого типа точки не бывает таких заданий",
                    "image_url": None, 
                    "options": None}
        
        if point.point_type == PT.POINT_TYPE_TASK or point.point_type == PT.POINT_TYPE_PHOTO:
            # переведм в нужный статус
            await self.users_service.set_waiting_answer(user.user_id, user.current_game_id, point.point_type,
                                               point.point_id, point.wait_ttl_sec)
            return {"type": "show_task",                     
                    "text": point.question_text,
                    "image_url": point.question_image_url, 
                    "options": None}
            
            logger.info(point.point_type)
        if point.point_type == PT.POINT_TYPE_TEST:
            # переведм в нужный статус
            print ("зашли в тест тайп")
            if not point.point_options:
                return {"type": "error",                     
                    "text": "Точка не настроена",
                    "image_url": None, 
                    "options": None}                
            
            await self.users_service.set_waiting_answer(user.user_id, user.current_game_id, point.point_type,
                                                point.point_id, point.wait_ttl_sec)
            # создадим кнопки, в каждой текст берем из точки, а ответ передаем в параметры 
            # Потом будем сравнивать с ответом
            options = [
                {"text": text, "code": code}
                for text, code in point.point_options.items()
                ]
            
            return {"type": "show_test",                     
                    "text": point.question_text,
                    "image_url": point.question_image_url, 
                    "options": options}   
