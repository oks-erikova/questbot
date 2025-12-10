from datetime import datetime, timedelta, timezone

from app.services.users import UsersService
from app.services.submission import SubmissionService
from app.services.user_points import UserPointsService
from app.services.game import GameService
from app.services.point_logic import PointLogicService

from app.constants.points_types import PointsTypes as PT
from app.constants.states import States as S
from app.models.user_model import UserModel

from loguru import logger

# сервис для обработки основной логики игры 
class GameLogicService:
    def __init__(self):        
        self.users_service = UsersService()
        self.submission_service = SubmissionService()
        self.users_points_service = UserPointsService()
        self.game_service = GameService()
        self.point_logic_service = PointLogicService()

    # логика проверки введенного текста 
    async def handle_text(self, user: UserModel, message_text:str):
        await self.submission_service.add_submission(user.user_id, user.state_point_id, PT.SUBMISSION_TYPE_TEXT, 
                                                       message_text, user.current_game_id)  
        # Если статус - ждём ник
        if user.user_state == S.USER_WAITING_NICKNAME:
            new_nickname = message_text                    
            # попробуем сменить ник
            is_nickname_set = await self.users_service.change_nickname(user.user_id, new_nickname)
            # если ник занят, ошибка, выходим из обработки, чтобы пользователь мог задать другой ник
            if not is_nickname_set:                
                return {"text": "Такой ник уже занят. Введи другой.", 
                        "type": "error",
                        "point_id": None, 
                        "max_attempts": None,
                        "is_taken": None, 
                        "wait_ttl": None,
                        "point_type": None}
            # если сменился, то сбрасываем статус ожидания ника и выходим                    
            await self.users_service.set_free_state(user.user_id, user.current_game_id)
            return {"text": f"Ник сохранён: {new_nickname}", 
                    "type": "ok", 
                    "point_id": None,
                    "max_attempts": None,
                    "is_taken": None,
                    "wait_ttl": None,
                    "point_type": None} 

        # для остальных обработок проверим, активная ли игра 
        is_game_active = await self.game_service.is_game_active(user.current_game_id) # запросили да/нет  
        if not is_game_active:
            return {"text": "Игра еще не началась или уже закончилась", 
                    "type": "error",
                    "point_id": None,
                    "max_attempts": None,
                    "is_taken": None,
                    "wait_ttl": None,
                    "point_type": None}
        
        # если статус = ждет ответа на тест, то вообще выходим, так как там тип другой у ответа
        if user.user_state == S.USER_WAITING_TEST_ANSWER:  
            return {"text": "Чтобы ответить на вопрос, нажмите на кнопку", 
                    "type": "error",
                    "point_id": None,
                    "max_attempts": None,
                    "is_taken": None,
                    "wait_ttl": None,
                    "point_type": None}           
                    
        # если статус = ждет ответа на фото задание, то вообще выходим, так как там тип другой у ответа
        if user.user_state == S.USER_WAITING_PHOTO:        
            return {"text": "Сейчас от тебя ожидается фото", 
                    "type": "error",
                    "point_id": None,
                    "max_attempts": None,
                    "is_taken": None,
                    "wait_ttl": None,
                    "point_type": None}
            
        # если статус - ждем ответ, это или текстовый ответ на задание или кодовое слово    
        if user.user_state == S.USER_WAITING_SIMPLE_ANSWER:
            answer = message_text
            result = await self.point_logic_service.check_answer(user, answer, PT.INPUT_TYPE_TEXT)            
            return {"text": f"{result["text"]}", 
                    "type": f"{result["type"]}",
                    "point_id": None,
                    "max_attempts": None,
                    "is_taken": None,
                    "wait_ttl": None,
                    "point_type": None}
            
        # если статус - свободен, то тогда воспринимаем, это как новый код
        if user.user_state == S.USER_FREE:
            # обработаем ответ пользователя
            code = message_text 
            result = await self.handle_code_free(user.user_id, code, user.current_game_id)            
            return {"text": f"{result["text"]}", 
                    "type": f"{result["type"]}",
                    "point_id": f"{result["point_id"]}",
                    "max_attempts": f"{result["max_attempts"]}",
                    "is_taken": f"{result["is_taken"]}",
                    "wait_ttl": f"{result["wait_ttl"]}",
                    "point_type": f"{result["point_type"]}"} 
           
        return {"text": "Не удалось обработать ваш ответ, обратитесь к админу (handle_text)", 
                "type": "error",
                "point_id": None,
                "max_attempts": None,
                "is_taken": None,
                "wait_ttl": None,
                "point_type": None}       
            
    # обработчик получения фото     
    async def handle_photo(self, user: UserModel, file_id: str):   
        # добавляем саб
        await self.submission_service.add_submission(user.user_id, user.state_point_id, PT.SUBMISSION_TYPE_PHOTO, 
                                                       file_id, user.current_game_id)          
        # если сейчас не ждем фотку, ошибка
        if user.user_state != S.USER_WAITING_PHOTO:
            return {"text":"Фото сейчас не требуется."}
        # проверим, активная ли игра 
        is_game_active = await self.game_service.is_game_active(user.current_game_id) # запросили да/нет  
        if not is_game_active:
            return {"text": "Игра еще не началась или уже закончилась"}
        result = await self.point_logic_service.check_answer(user,file_id, PT.INPUT_TYPE_PHOTO)
        return {"text":f"{result["text"]}"}


    # обработчик нажатия на кнопку с ответом теста    
    async def handle_test(self, user: UserModel, point_id: int, answer_code: str):   
        # добавляем саб
        await self.submission_service.add_submission(user.user_id, point_id, PT.SUBMISSION_TYPE_INLINE_COMMAND, 
                                                       answer_code, user.current_game_id)   
        # проверим, активная ли игра 
        is_game_active = await self.game_service.is_game_active(user.current_game_id) # запросили да/нет  
        if not is_game_active:
            return {"text": "Игра еще не началась или уже закончилась"}
        # юзер может ответит на тест, если он сейчас в ожидании ответа на тест по этой точке
        if user.user_state == S.USER_WAITING_TEST_ANSWER and user.state_point_id == point_id:
            result = await self.point_logic_service.check_answer(user, answer_code, PT.INPUT_TYPE_TEST)   
            return {"text": f"{result["text"]}"} 
        return {"text": "Сейчас от тебя ожидается другой ответ"}
     

    # обработчик ввода текат юзером, когда статус свободен
    # return вернет три параметра: 
    #       type: тип ответа - покажет, какой результат обработки    #               
    #       point_id       id поинта 
    #       text текст, который показываем пользователю
    async def handle_code_free(self, user_id, code: str, current_game_id: int):

        # сначала проверим, есть ли точчка с таким кодом
        point = await self.game_service.get_point(code, current_game_id)
        
        # если точки с таким кодом нет, то фиксируем попытку и выходим 
        if not point:            
            await self.users_service.add_fail_attempt(user_id, current_game_id)            
            return {"type": "error", 
                    "point_id": None,                     
                    "text": "Такой точки не существует. Проверь и попробуй ещё раз.",
                    "max_attempts": None, 
                    "is_taken": None,
                    "wait_ttl": None,
                    "point_type": None}
       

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
                    "text": "Не получилось сохранить взятие, обратитесь к администратору.",
                    "max_attempts": None,
                    "is_taken": None,
                    "wait_ttl": None,
                    "point_type": None}

        # если точка не доступна для взяти
        if not user_point and is_available ==False:
            return {"type": "error", 
                    "point_id": point.point_id,
                    "text": "Точка для вас пока недоступна, так как не взяты обязательные для ее взятия точки.",
                    "max_attempts": None,
                    "is_taken": None,
                    "wait_ttl": None,
                    "point_type": None}

        # если точка была провалена
        if user_point.is_taken and user_point.user_point_state == S.USER_POINT_FAILED:            
            return {"type": "already_failed", 
                    "point_id": point.point_id,
                    "text": "По этой точке больше ответы не принимаются",
                    "max_attempts": None,
                    "is_taken": None,
                    "wait_ttl": None,
                    "point_type": None}
        
        # если точка уже была успешно взята
        if user_point.is_taken and user_point.user_point_state == S.USER_POINT_SOLVED:            
            return {"type": "already_solved", 
                    "point_id": point.point_id,
                    "text": "Вы уже брали эту точку",
                    "max_attempts": None,
                    "is_taken": None,
                    "wait_ttl": None,
                    "point_type": None}

        # если точка сейчас ждет подтверждения
        if user_point.is_taken and user_point.user_point_state == S.USER_POINT_PENDING_APPROVE:            
            return {"type": "pending_approve", 
                    "point_id": point.point_id,
                    "text": "Ожидайте подтверждения взятия модератором",
                    "max_attempts": None,
                    "is_taken": None,
                    "wait_ttl": None,
                    "point_type": None}
        
        wait_ttl = point.wait_ttl_sec/60        
        # если была проставя точка, которую взяли и активировали, то ее сразу закрываем 
        if not user_point.is_taken and point.point_type == PT.POINT_TYPE_SIMPLE:      
            # проставим, что она выполнена            
            await self.users_points_service.update_user_point_state(user_id = user_id, point_id = point.point_id, 
                                                                    game_id = current_game_id,
                                                                    state = S.USER_POINT_SOLVED, point_score = 0, 
                                                                    data_for_approve = None)    
            # отдадим ответ 
            return {"type": "simple_take", 
                    "point_id": point.point_id,
                    "text": f"Взятие точки засчитано! Ты заработал {point.score_take}",
                    "max_attempts": None,
                    "is_taken": str(user_point.is_taken),
                    "wait_ttl": str(wait_ttl),
                    "point_type": point.point_type}
        
 
        # если это точка не симпл, она активирована, то по ней вернем ответ с предложением поиграть
        if (user_point.user_point_state == S.USER_POINT_ACTIVATED 
            and point.point_type != PT.POINT_TYPE_SIMPLE):            
            # вернем инфо об этом, чтобы дальше выдать предложение о прохождении задания
            return {"type": "suggest_game", 
                    "point_id": point.point_id,
                    "text": f"Взятие точки засчитано! Ты заработал {point.score_take}",
                    "max_attempts": user_point.attempts_left,
                    "is_taken": str(user_point.is_taken),
                    "wait_ttl": str(wait_ttl), 
                    "point_type": point.point_type }
              
        return {"type": "error", 
                "point_id": point.point_id,
                "text": "Неизвестный тип точки, обратись к админу (handle_code_free)",
                "max_attempts": None, 
                "is_taken": None,
                "wait_ttl": None,
                "point_type": None}

    # логика для понимания, что показать пользователю 
    # если он хочет поиграть в игру
    # возвращаем данные: type text image_url, options
    async def show_game(self, user: UserModel, point_id: int):
        # проверим, активная ли игра 
        is_game_active = await self.game_service.is_game_active(user.current_game_id) # запросили да/нет  
        if not is_game_active:
            return {"type": "error",                     
                    "text": "Игра еще не началась или уже закончилась",
                    "image_url": None, 
                    "options": None, 
                    "max_attempts": None}
        
        # проверим, что юзер в свободном режиме, иначе он не может играть, пока не закончит прошлое
        if user.user_state != S.USER_FREE:
            return {"type": "error",                     
                    "text": "Необходимо сначала выполнить текущее задание",
                    "image_url": None, 
                    "options": None, 
                    "max_attempts": None}
        
        # получим тип точки, текст задания и варианты ответов для теста
        point = await self.game_service.get_point_by_id(point_id, user.current_game_id)
        if not point:
            return {"type": "error",                     
                    "text": "Произошла ошибка при получении точки для показа игры, обратитесь к администратору",
                    "image_url": None, 
                    "options": None,
                    "max_attempts": None}

        # если точка не таск, задание или фото, то не можем играть, на всякий случай проверяем 
        if point.point_type == PT.POINT_TYPE_SIMPLE:              
            return {"type": "error",                     
                    "text": "Для этого типа точки не бывает таких заданий",
                    "image_url": None, 
                    "options": None,
                    "max_attempts": None}
        
        options = None
        # если точка - тест
        if point.point_type == PT.POINT_TYPE_TEST:           
            if not point.point_options:
                return {"type": "error",                     
                        "text": "Точка-тест не настроена",
                        "image_url": None, 
                        "options": None,
                        "max_attempts": None}         
            options = [
                {"text": text, "code": code}
                for text, code in point.point_options.items()
                ]
        # установим статус ожидания по точке
        await self.users_service.set_waiting_answer(user.user_id, user.current_game_id, point.point_type,
                                               point.point_id, point.wait_ttl_sec)    
        # вернем ответ
        return {"type": "show",                     
                "text": point.question_text,
                "image_url": point.question_image_url, 
                "options": options, 
                "max_attempts": point.max_attempts}   

# логика проверки нажатия кнопки отмены задания 
    async def handle_cancel_game_answer(self, user: UserModel, point_id:int) -> str:
        # проверим, что пользователь реально в статусе ожидание ответа по этой точке
        if (user.user_state in (S.USER_WAITING_SIMPLE_ANSWER, S.USER_WAITING_TEST_ANSWER) 
            and user.state_point_id == point_id):
            # спишем попытку            
            result = await self.point_logic_service.failed_point(user.user_id, point_id, user.current_game_id)
            if result["type"] == "failed":
                return ("К сожалению, ты отменил ответ "
                            "и последняя попытка сгорела. Больше ответы по этой точке не принимаются.") 
            return (f"К сожалению, ты отменил ответ, но у тебя еще есть {result["left_attempts"]}. ")            
        if (user.user_state in (S.USER_WAITING_PHOTO) 
            and user.state_point_id == point_id):
            # сбросим его в ожидание            
            result = await self.users_service.set_free_state(user.user_id, user.current_game_id)
            return ("К сожалению, ты отменил ответ. Чтобы играть снова, введи еще раз код этой точки ")                            
        
        return (f"Сейчас от тебя не ожидается ответ по этой точке.")            