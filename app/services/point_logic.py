from datetime import datetime, timedelta, timezone

from app.services.users import UsersService
from app.services.submission import SubmissionService
from app.services.user_points import UserPointsService
from app.services.game import GameService

from app.constants.points_types import PointsTypes as PT
from app.constants.states import States as S
from app.models.user_model import UserModel

from app.utils import pluralize
from app.utils import norm_str
from loguru import logger
import string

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

        #logger.info(is_answer_correct)
        #logger.info(is_input_typer_correct)
        #logger.info(input_type)
        # если это таск или кодовое слово и мы ждем как раз текст
        if input_type == PT.INPUT_TYPE_TEXT and point.point_type in (PT.POINT_TYPE_TASK,                                                                      
                                                                     PT.POINT_TYPE_CODEWORD):
            is_answer_correct = await self.is_answer_correct(point.correct_answer, answer)
            is_input_typer_correct = True
        
        # если это тест и мы ждем как раз его
        if input_type == PT.INPUT_TYPE_TEST and point.point_type == PT.INPUT_TYPE_TEST:
            is_answer_correct = await self.is_answer_correct(point.correct_answer, answer)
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
            result = await self.failed_point(user.user_id, point.point_id, user.current_game_id, True)
            return {"type": "error",                     
                    "text": result['text']}
        
        # ответ дан верно и подтверждения не надо        
        if is_answer_correct and not point.confirmation_required:
            await self.close_solved_point(user.user_id, point.point_id, point.score_solve, 
                                          user.current_game_id, True)
            results = await self.users_points_service.get_user_results(user.user_id, user.current_game_id)
            word_total_score = pluralize.pluralize(results.total_score, "балл", "балла", "баллов")  
            word_score = pluralize.pluralize(point.score_solve, "балл", "балла", "баллов")  
            return {"type": "solved",                     
                    "text": f"✅ Ответ правильный! Ты заработал {point.score_solve} {word_score}\n"
                            f"Теперь твой баланс {results.total_score} {word_total_score}"}
        
        # ответ дан верно и подтверждение надо     
        if is_answer_correct and point.confirmation_required:
            await self.close_pending_approve_point(user.user_id, point.point_id,answer, user.current_game_id )
            return {"type": "pending_approve",                     
                    "text": "✅ Твой ответ отправлен на подтверждение модератором, ожидайте подтверждения!"}

        return {"type": "error",                     
                "text": "Ответ не может быть обработан, обратитесь к админу.(check_answer)"}

    # проверка совпадения ответа с ответом точки
    async def is_answer_correct(self, correct_answer: str,  answer: str) -> bool:        
        if norm_str.normalize_answer(correct_answer) == norm_str.normalize_answer(answer):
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
    async def close_pending_approve_point(self, user_id: int, point_id:int,data_str:str, game_id: int):
        # ставим статус , что он в ожидании подтверждения фотки
        await self.users_points_service.update_user_point_state(user_id = user_id, point_id = point_id , 
                                                                game_id = game_id, 
                                                                state = S.USER_POINT_PENDING_APPROVE,
                                                                 point_score= 0, data_for_approve = data_str)
        await self.users_service.set_free_state(user_id, game_id)
        

    # логика закрытия точки с правильным ответом
    async def close_solved_point(self, user_id: int, point_id:int,
                                 score_solve:int, game_id: int, set_free: bool):    
        
        if set_free:
            await self.users_service.set_free_state(user_id, game_id)
        await self.users_points_service.update_user_point_state(user_id = user_id, point_id= point_id, 
                                                                game_id = game_id, 
                                                                state = S.USER_POINT_SOLVED, point_score = score_solve, 
                                                                data_for_approve = None)
        

    # логика обработки точки с фейлом
    async def failed_point(self, user_id: int, point_id:int , game_id: int, set_free: bool):    
        # добавить пересчет попыток и сброс на фейлд                    
        left_attempts = await self.users_points_service.update_user_point_attempts_left(user_id, point_id, 
                                                                        game_id)
        
        if not left_attempts:
            left_attempts = 0
        
        if set_free:
            # сбрасыавет статус пользователя 
            await self.users_service.set_free_state(user_id, game_id)
        
        word_attemts = pluralize.pluralize(left_attempts, "попытка", "попытки", "попыток")        
        text_1 = f"❌ Ответ неправильный. Можешь попробовать еще раз (для этого введи еще раз код точки), у тебя осталось {left_attempts} {word_attemts}."
        text_2 = "❌ Ответ неправильный. К сожалению, все попытки истрачены, ответы больше не принимаются. "
        if set_free == False:
            text_1 = f"❌ Твое фото было отклонено. Можешь попробовать еще раз, у тебя осталось {left_attempts} {word_attemts}."
            text_2 = "❌ Твое фото было отклонено, все попытки по этой точке истрачены, ответы больше не принимаются."
        
        if int(left_attempts) <= 0:
            return {"type": "failed",                     
                    "text": text_2, 
                    "left_attempts": None}
        else:
            return {"type": "solved",                     
                    "text": text_1,
                    "left_attempts": f"{left_attempts} {word_attemts}"}       
    
   