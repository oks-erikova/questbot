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
from app.utils import pluralize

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
                        "message_answer_url": None}
            # если сменился, то сбрасываем статус ожидания ника и выходим                    
            await self.users_service.set_free_state(user.user_id, user.current_game_id)
            return {"text": f"✅ Ник сохранён: {new_nickname}", 
                    "type": "ok",
                    "point_id": None,
                    "message_answer_url": None} 

        # для остальных обработок проверим, активная ли игра 
        is_game_active = await self.game_service.is_game_active(user.current_game_id) # запросили да/нет  
        if not is_game_active:
            return {"text": "Игра еще не началась или уже закончилась", 
                    "type": "error",
                    "point_id": None,
                    "message_answer_url": None}
        
        # если статус = ждет ответа на тест, то вообще выходим, так как там тип другой у ответа
        if user.user_state == S.USER_WAITING_TEST_ANSWER:  
            return {"text": "Чтобы ответить на вопрос, нажмите на кнопку", 
                    "type": "error",
                    "point_id": None,
                    "message_answer_url": None}           
                    
        # если статус = ждет ответа на фото задание, то вообще выходим, так как там тип другой у ответа
        if user.user_state == S.USER_WAITING_PHOTO:        
            return {"text": "Сейчас от тебя ожидается фото", 
                    "type": "error",
                    "point_id": None,
                    "message_answer_url": None}
            
        # если статус - ждем ответ, это или текстовый ответ на задание или кодовое слово    
        if user.user_state == S.USER_WAITING_SIMPLE_ANSWER:
            answer = message_text
            result = await self.point_logic_service.check_answer(user, answer, PT.INPUT_TYPE_TEXT)            
            return {"text": f"{result['text']}", 
                    "type": f"{result['type']}",
                    "point_id": None,
                    "message_answer_url": None}
            
        # если статус - свободен, то тогда воспринимаем, это как новый код
        if user.user_state == S.USER_FREE:
            # обработаем ответ пользователя
            code = message_text 
            #logger.info(code)
            result = await self.handle_code_free(user.user_id, code, user.current_game_id)     
            #logger.info(result["text"])       
            word_attemts = pluralize.pluralize(result["max_attempts"], "попытка", "попытки", "попыток")
            word_ttl = pluralize.pluralize(result["wait_ttl"], "минута", "минуты", "минут")
            #logger.info(result["message_answer_url"])
            if result["type"] == "simple_take":
                return {"text": result["text"], 
                        "type": result["type"],
                        "point_id": result["point_id"],
                        "message_answer_url": result["message_answer_url"]} 

            #logger.info (result["type"])
            #logger.info (result["is_taken"])
            if result["type"] == "suggest_game":
                
                # соберем текст ответа
                mes_to_user = None           
                # если это первое взятие
                if result["is_taken"] == "False":
                    if result["point_type"] == PT.POINT_TYPE_PHOTO:
                        mes_to_user = (f"{result['text']}\n\n"
                                    f"🎄 <b>Ура</b>, тебе доступна новая игра ✨\n"
                                    f"Сыграй со мной и получи <b>дополнительный балл</b> за правильно выполненное задание или верный ответ 🎁\n"                                
                                    f"🕐 На ответ дается {result['wait_ttl']} {word_ttl}, будь внимателен, иначе попытка сгорит! \n"
                                    f"Если не успеешь — не беда! ❄️\n"
                                    f"Просто введи код точки ещё раз и продолжи приключение ☃️")
                    else:
                        mes_to_user = (f"{result['text']}\n\n"
                                    f"🎄 <b>Ура</b>, тебе доступна новая игра ✨\n"
                                    f"Сыграй со мной и получи дополнительный балл за правильно выполненное задание или верный ответ!\n"
                                    f"У тебя будет {result['max_attempts']} {word_attemts} ввести правильный ответ!\n"
                                    f"🕐 На ответ дается {result['wait_ttl']} {word_ttl}, будь внимателен, иначе попытка сгорит!\n"                                    
                                    f"Если попытки останутся, введи код точки ещё раз и продолжи приключение ☃️")  
                # если не первое
                else:
                    if result["point_type"] == PT.POINT_TYPE_PHOTO:
                        mes_to_user = (f"🎄 Ты готов попробовать еще раз?\n"
                                    f"🕐 На ответ дается {result['wait_ttl']} {word_ttl} \n"
                                    f"Если не успеешь — не беда! ❄️\n"
                                    f"Просто введи код точки ещё раз и продолжи приключение ☃️")
                    else:
                        mes_to_user = (f"🎄 Ты готов попробовать еще раз?\n"                                      
                                    f"У тебя будет {result['max_attempts']} {word_attemts} ввести правильный ответ!\n"
                                    f"🕐 На ответ дается {result['wait_ttl']} {word_ttl}, будь внимателен, иначе попытка сгорит!\n"
                                    f"Если попытки останутся, введи код точки ещё раз и продолжи приключение ☃️")  
                return {"text": mes_to_user, 
                        "type": f"{result['type']}",
                        "point_id": result["point_id"],
                        "message_answer_url": None} 
            return {"text": result["text"], 
                    "type": f"{result['type']}",
                    "point_id": result["point_id"],
                    "message_answer_url": None} 
           
        return {"text": "Не удалось обработать ваш ответ, обратитесь к админу (handle_text)", 
                "type": "error",
                "point_id": None,
                "message_answer_url": None}       
            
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
        return {"text":f"{result['text']}"}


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
            return {"text": f"{result['text']}"} 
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
                    "text": "Упс, не нашел такой код! Проверь и попробуй ещё раз.",
                    "max_attempts": None, 
                    "is_taken": None,
                    "wait_ttl": None,
                    "point_type": None,
                    "message_answer_url": None}
       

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
                    "text": "Не получилось сохранить ответ, обратитесь к администратору.",
                    "max_attempts": None,
                    "is_taken": None,
                    "wait_ttl": None,
                    "point_type": None,
                    "message_answer_url": None}

        # если точка не доступна для взяти
        if not user_point and is_available ==False:
            return {"type": "error", 
                    "point_id": point.point_id,
                    "text": "Ты еще не собрал достаточное количество букв. Собери и возвращайся!",
                    "max_attempts": None,
                    "is_taken": None,
                    "wait_ttl": None,
                    "point_type": None,
                    "message_answer_url": None}

        # если точка была провалена
        if user_point.is_taken and user_point.user_point_state == S.USER_POINT_FAILED:            
            return {"type": "already_failed", 
                    "point_id": point.point_id,
                    "text": "По этой точке больше ответы не принимаются",
                    "max_attempts": None,
                    "is_taken": None,
                    "wait_ttl": None,
                    "point_type": None,
                    "message_answer_url": None}
        
        # если точка уже была успешно взята
        if user_point.is_taken and user_point.user_point_state == S.USER_POINT_SOLVED:            
            return {"type": "already_solved", 
                    "point_id": point.point_id,
                    "text": "Ты уже присылал такой код!",
                    "max_attempts": None,
                    "is_taken": None,
                    "wait_ttl": None,
                    "point_type": None,
                    "message_answer_url": None}

        # если точка сейчас ждет подтверждения
        if user_point.is_taken and user_point.user_point_state == S.USER_POINT_PENDING_APPROVE:            
            return {"type": "pending_approve", 
                    "point_id": point.point_id,
                    "text": "Ожидайте подтверждения взятия модератором",
                    "max_attempts": None,
                    "is_taken": None,
                    "wait_ttl": None,
                    "point_type": None,
                    "message_answer_url": None}
        
        wait_ttl_nmb = point.wait_ttl_sec/60
        wait_ttl = str(int(wait_ttl_nmb)) if wait_ttl_nmb.is_integer() else str(wait_ttl_nmb)

        word_score = pluralize.pluralize(point.score_take, "балл", "балла", "баллов")   
        results = await self.users_points_service.get_user_results(user_id, current_game_id)
        word_total_score = pluralize.pluralize(results.total_score, "балл", "балла", "баллов")  
        # сформируем текст для ответа 
        # сделаем разный ответ при списании балла и начислении балла
        point_info_to_user = ""
        if point.message_answer:
            point_info_to_user = (f"Запомни дополнительную информацию, она тебе пригодится: {point.message_answer}")
        mes_to_user = None        
        if point.score_take > 0:
            mes_to_user = (f"Ура! Код засчитан! Ты заработал {point.score_take} {word_score}\n"
                        f"Теперь твой баланс {results.total_score} {word_total_score}\n"
                        f"{point_info_to_user}")
        elif point.score_take < 0:
            mes_to_user = (f"Оооой, этот код забрал {point.score_take} {word_score}\n"
                        f"Теперь твой баланс {results.total_score} {word_total_score}\n"
                        f"{point_info_to_user}")
        else:
            mes_to_user = (f"Код засчитан! Он не приносит баллы. \n"
                        f"Твой баланс {results.total_score} {word_total_score}\n"
                        f"{point_info_to_user}")
        

        # если была проставя точка, которую взяли и активировали, то ее сразу закрываем 
        # сейчас для нее берем юрл для показа, но потом надо переделать
        if not user_point.is_taken and point.point_type == PT.POINT_TYPE_SIMPLE:      
            # проставим, что она выполнена            
            await self.users_points_service.update_user_point_state(user_id = user_id, point_id = point.point_id, 
                                                                    game_id = current_game_id,
                                                                    state = S.USER_POINT_SOLVED, point_score = 0, 
                                                                    data_for_approve = None)    
            # отдадим ответ 
            return {"type": "simple_take", 
                    "point_id": point.point_id,
                    "text": mes_to_user,
                    "max_attempts": None,
                    "is_taken": str(user_point.is_taken),
                    "wait_ttl": str(wait_ttl),
                    "point_type": point.point_type,
                    "message_answer_url": point.question_image_url}
        
 
        # если это точка не симпл, она активирована, то по ней вернем ответ с предложением поиграть
        if (user_point.user_point_state == S.USER_POINT_ACTIVATED 
            and point.point_type != PT.POINT_TYPE_SIMPLE):            
            # вернем инфо об этом, чтобы дальше выдать предложение о прохождении задания
            return {"type": "suggest_game", 
                    "point_id": point.point_id,
                    "text": mes_to_user,
                    "max_attempts": user_point.attempts_left,
                    "is_taken": str(user_point.is_taken),
                    "wait_ttl": str(wait_ttl), 
                    "point_type": point.point_type,
                    "message_answer_url": None}
              
        return {"type": "error", 
                "point_id": point.point_id,
                "text": "Неизвестный тип сообщения, обратись к админу (handle_code_free)",
                "max_attempts": None, 
                "is_taken": None,
                "wait_ttl": None,
                "point_type": None,
                "message_answer_url": None}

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
            result = await self.point_logic_service.failed_point(user.user_id, point_id, user.current_game_id, True)
            if result["type"] == "failed":
                return ("К сожалению, ты отменил ответ "
                            "и последняя попытка сгорела. Больше ответы по этой точке не принимаются.") 
            return (f"К сожалению, ты отменил ответ, но у тебя еще есть {result['left_attempts']}. ")            
        if (user.user_state in (S.USER_WAITING_PHOTO) 
            and user.state_point_id == point_id):
            # сбросим его в ожидание            
            result = await self.users_service.set_free_state(user.user_id, user.current_game_id)
            return ("К сожалению, ты отменил ответ. Чтобы играть снова, введи еще раз код этой точки ")                            
        
        return (f"Сейчас от тебя не ожидается ответ по этой точке.")            
    

    # логика выдачи результатов 
    async def handle_results(self, user: UserModel) -> str:
        # добавляем саб
        await self.submission_service.add_submission(user.user_id, user.state_point_id, PT.SUBMISSION_TYPE_COMMAND, 
                                                       "/results", user.current_game_id)   
        if (user.user_state != S.USER_FREE):
            return ("Сначала закончи текущее задание, потом посмотри результаты")
        
        results = await self.users_points_service.get_user_results(user.user_id, user.current_game_id)        
        mes = (
            f"❄️ <b>Твои новогодние игровые результаты:</b> ❄️\n\n"
            f"🎁 Всего найдено: <b>{results.total_points}</b> "
            f"{pluralize.pluralize(results.total_points, 'код', 'кода', 'кодов')}</b>"           
            f"💫 Всего заработано: <b>{results.total_score}</b> "
            f"{pluralize.pluralize(results.total_score, 'балл', 'балла', 'баллов')}\n\n"
            f"🎄 Ты — молодец! Продолжай спасать Снеговиков! ☃️✨"
            )

        #mes = (
        #    f"❄️ <b>Твои новогодние игровые результаты:</b> ❄️\n\n"
        #    f"🎁 Всего открыто: <b>{results.total_points}</b> "
        #    f"{pluralize.pluralize(results.total_points, 'код', 'кода', 'кодов')}\n"
        #    f"✨ Частично решено (игра ещё не сыграна до конца): <b>{results.activated_points}</b> "
        #    f"{pluralize.pluralize(results.activated_points, 'код', 'кода', 'кодов')}\n"
        #    f"✅ Полностью решено: <b>{results.solved_points}</b> "
        #    f"{pluralize.pluralize(results.solved_points, 'код', 'кода', 'кодов')}\n"
        #    f"💥 Провалено: <b>{results.failed_points}</b> "
        #    f"{pluralize.pluralize(results.failed_points, 'код', 'кода', 'кодов')}\n"
        #    f"⏳ Ожидает подтверждения: <b>{results.pending_points}</b> "
        #    f"{pluralize.pluralize(results.pending_points, 'код', 'кода', 'кодов')}\n\n"
        #    f"💫 Всего заработано: <b>{results.total_score}</b> "
        #    f"{pluralize.pluralize(results.total_score, 'балл', 'балла', 'баллов')}\n\n"
        #    f"🎄 Ты — молодец! Продолжай спасать Снеговика! ☃️✨"
        #    )

        return (mes)      