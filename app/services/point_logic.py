from datetime import datetime, timedelta, timezone

from app.services.users import UsersService
from app.services.submission import SubmissionService
from app.services.user_points import UserPointsService
from app.services.game import GameService

from app.constants.points_types import PointsTypes as PT
from app.constants.states import States as S
from app.models.user_model import UserModel

from loguru import logger

# сервис для обработки основной логики игры 
class PointLogicService:
    def __init__(self):        
        self.users_service = UsersService()
        self.submission_service = SubmissionService()
        self.users_points_service = UserPointsService()
        self.game_service = GameService()
        
    # проверка простого ответа (задание)    
    # сюда приходит текст, когда мы точно знаем, что человеку надо проверить 
    # уже ранее проверено, что тут : 
    #       или текст и ожидание простого ответа
    #       или фото и ожидание фото 
    #       или текст и ожидание ответа на тест 
    # input_type: text  test  photo
    # возвращаем ретурн с параметрами 
    #               type - тип ответа - error / ok 
    #               text - текст ответа
    async def check_answer(self, user: UserModel, answer_data: str, input_type: str):        
        #получим ответ
        answer = answer_data.strip()

        # получим точку, по которой мы ждем ответ
        point = await self.game_service.get_point_by_id(user.state_point_id, user.current_game_id)
        if not point:
            return {"type": "error",                     
                    "text": "Ошибка ввода, обратись к админу (проверка ответа по несуществующей точке)"}
        
        # параметр, который определит корректность ответа
        is_answer_correct = False
        # параметр, который определит корректность соответствия типа ответа и точки ожидания
        is_input_typer_correct = False

        # Если это фото и мы ждем от него фото
        if input_type == PT.INPUT_TYPE_PHOTO and point.point_type == PT.POINT_TYPE_PHOTO: 
            is_answer_correct = True
            is_input_typer_correct = True

        # если это таск или кодовое слово и мы ждем как раз текст
        if input_type == PT.INPUT_TYPE_TEXT and point.point_type in (PT.POINT_TYPE_TASK,                                                                      
                                                                     PT.POINT_TYPE_CODEWORD):
            is_answer_correct = self.is_answer_correct(point.correct_answer, answer)
            is_input_typer_correct = True
        
        # если это тест и мы ждем как раз его
        if input_type == PT.INPUT_TYPE_TEST and point.point_type == PT.INPUT_TYPE_TEST:
            is_answer_correct = self.is_answer_correct(point.correct_answer, answer)
            is_input_typer_correct = True

        # сильно тут не будем расписывать, что не так, как по идее сюда вообще не должно заходить        
        if is_input_typer_correct == False:
            return {"type": "error",                     
                    "text": "Сейчас от тебя ожидается другой тип ответа"}


        # проверили, что все типы совпадают, проверили корректность присланного ответа 

        # теперь будем закрывать в зависимости от трех состояний: 
        #   корректно и подтверждение надо
        #   корректно и подтверждение не надо
        #   не корректно

        # ответ дан неверно
        if not is_answer_correct:
            self.failed_point()
            return {"type": "error",                     
                    "text": "К сожалению, ответ неверный! Можешь попробовать еще раз. "}
        
        # ответ дан верно и подтверждения не надо        
        if is_answer_correct and not point.confirmation_required:
            self.close_solved_point()
            return {"type": "solved",                     
                    "text": f"Ответ правильный! Взятие точки полностью засчитано! Ты заработал {point.score_solve}"}
        
        # ответ дан верно и подтверждение надо     
        if is_answer_correct and point.confirmation_required:
            self.close_pending_approve_point()
            return {"type": "pending_approve",                     
                    "text": "Твой ответ отправлен на подтверждение модератором, ожидайте подтверждения!"}

        return {"type": "error",                     
                "text": "Ответ не может быть обработан, обратитесь к админу.(check_answer)"}

    # проверка совпадения ответа с ответом точки
    async def is_answer_correct(self, correct_answer: str,  answer: str) -> bool:
        if correct_answer == answer:
            return True
        return False


        # если фотка и совпадает, то фотку сохраняем
        # если текст и совпадает, то проверяем корректность ответа
        # если ответ некорректный, то снимаем статус ожидания, ставим фейл - попытку 
        # и сразу проверяем, если фейл попытки закончились. то надо фейлить все взятие точки
        # 
        # если точку подтверождать не надо и ответ корректный, 
        # то переводим ее в успех, начисляем баллы, снимаем стаутс ожидания
        # елси точку подтверждать надо и ответ корректный,
        # то переводим в ожидание подтверждения , снимапем статус ожидания

    # логика перевода точки в статус ожидание подтверждения
    async def close_pending_approve_point(self):
        return "ok"

    # логика закрытия точки с правильным ответом
    async def close_solved_point(self, user: UserModel):    
        
        await self.users_service.clear_state(user.user_id, user.current_game_id)
        await self.users_points_service.update_user_point_state(user_id = user.user_id, point_id= point.point_id, 
                                                                game_id = user.current_game_id, 
                                                                state = S.USER_POINT_SOLVED, point_score = point.score_solve, 
                                                                data_for_approve = None)
        # надо добавить. что проверим, надо ли подтверждать 
        
        # ставим статус , что он в ожидании подтверждения фотки
        await self.users_points_service.update_user_point_state(user_id = user.user_id, state_point_id = user.state_point_id, 
                                                                game_id = user.current_game_id, 
                                                                state = S.USER_POINT_PENDING_APPROVE,
                                                                 point_score= 0, data_for_approve = file_id)
        await self.users_service.clear_state(user.user_id, user.current_game_id)

    # логика обработки точки с фейлом
    async def failed_point(self, user: UserModel, is_answer_correct: bool, ):    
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
    
   