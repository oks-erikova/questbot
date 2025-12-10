from datetime import datetime, timedelta, timezone

from app.db.repositories.users_repo import UsersRepo
from app.models.user_model import UserModel
from app.constants.states import States as S
from app.constants.points_types import PointsTypes as PT
# from app.services.point_logic import PointLogicService

# сервис для всех методов работы с юзерами: 
# все, что связано с пользователем и его состоянием в рамках игры
class UsersService:
    def __init__(self):
        self.repo = UsersRepo()
        
    # получить или создать пользователя в БД    
    # еавходе у нас телеграмм юзер, 
    # а на выходе: 
    #   юзер из БД, 
    #   признак "новый" да/нет
    #   признак "получилось ли установить ник" да/нет    
    async def get_or_create_user(self, tg_user) -> UserModel:        
        user_id = tg_user.id                
        tg_username = tg_user.username

        # пытаемся найти пользака, если он уже есть, 
        # то передаем его данные
        user = await self.repo.get_user(user_id)
        if user:            
            return UserModel(
                user_id = user_id,
                tg_username =  user['tg_username'],
                user_nickname = user['user_nickname'],
                current_game_id = user["current_game_id"],                
                user_state = user['user_state'],
                state_point_id = user['state_point_id'],
                state_expires_at = user['state_expires_at'],
                fail_attempts = user['fail_attempts'],
                solved_points = user['solved_points'],
                total_score = user['total_score'],
                is_new = False,                                
                is_nickname_set = False      
            )
        
        # если его еще нет, то создаем нового  

        # записываем пользака в БД
        await self.repo.create_user(user_id, tg_username)    

        # определим для него игровой ник
        new_nickname = None
        if tg_username:
            new_nickname = tg_username # если заполнено юзер нейм, его возьмем
        else:
            # если username нет — берём имя 
            name = (tg_user.full_name or tg_user.first_name or "").strip()
            if name:
                new_nickname = name            

        is_nickname_set = False
        if new_nickname:
            # поменяем для пользователя ник
            is_nickname_set = await self.change_nickname(user_id, new_nickname)
            
        # и возвращаем его и признак, что он новый
        # получаем пользователя еще раз, уже итогового и возвращаем его    
        user = await self.repo.get_user(user_id)        
        return UserModel(
            user_id = user_id,
            tg_username =  user['tg_username'],
            user_nickname = user['user_nickname'],
            current_game_id = user["current_game_id"],                
            user_state = user['user_state'],
            state_point_id = user['state_point_id'],
            state_expires_at = user['state_expires_at'],
            fail_attempts = user['fail_attempts'],
            solved_points = user['solved_points'],
            total_score = user['total_score'],
            is_new = True,                                
            is_nickname_set = is_nickname_set
        )

    # сменить текущую игру пользователя
    async def change_current_game(self, user_id: int, game_id: int) -> bool:
        return await self.repo.update_user_current_game(user_id, game_id) 
    
    # сменить ник юзера
    async def change_nickname(self, user_id: int, new_nickname: str) -> bool:
        return await self.repo.update_user_nickname(user_id, new_nickname)        



    # метод для установки статуса ожидания никнейма
    async def set_waiting_nickname(self, user_id: int, game_id: int):
        # надо получить дату из игры, но пока ставим фикс
        ttl_minutes = 2
        # подсчитаем дату 
        expires = datetime.now(timezone.utc) + timedelta(minutes=ttl_minutes) 
        await self.repo.upsert_user_game(
            user_id = user_id,
            game_id = game_id,
            user_state = S.USER_WAITING_NICKNAME,
            state_expires_at = expires
        )

    # метод для установки статуса ожидания  ответа по точке
    async def set_waiting_answer(self, user_id: int, game_id: int, 
                                 point_type: str, point_id: int, wait_ttl_sec: int):
        
        # подсчитаем дату 
        expires = datetime.now(timezone.utc) + timedelta(seconds=wait_ttl_sec) 
        # определим, какой статус проставить 
        user_state = S.USER_FREE
        match point_type:
            case PT.POINT_TYPE_PHOTO:
                user_state = S.USER_WAITING_PHOTO
            case PT.POINT_TYPE_TASK:
                user_state = S.USER_WAITING_SIMPLE_ANSWER
            case PT.POINT_TYPE_TEST:
                user_state = S.USER_WAITING_TEST_ANSWER
            case PT.POINT_TYPE_CODEWORD:
                user_state = S.USER_WAITING_SIMPLE_ANSWER

        await self.repo.upsert_user_game(
            user_id = user_id,
            game_id = game_id,
            user_state = user_state,
            state_point_id = point_id,
            state_expires_at = expires
        )

    # установить юзеру статус свободен 
    async def set_free_state(self, user_id: int, game_id: int):
        await self.repo.upsert_user_game(
            user_id = user_id,
            game_id = game_id,
            user_state = S.USER_FREE
        )                    

    # увеличить счетчки некорректных попыток
    async def add_fail_attempt(self, user_id: int, game_id: int):
        await self.repo.upsert_user_game(
            user_id = user_id,
            game_id = game_id,
            fail_attempt = 1
        )

    # метод проверяет. не надо ли сбросить статус ожидания и сбрасывает если надо
    async def reset_if_expired(self, user: UserModel) -> tuple[bool, str]:
        from app.services.point_logic import PointLogicService 
        pls = PointLogicService() 
        # если юзер не свободен и у него уже настало время сброса, то сбрасываем
        # надо проверить, если у него ожидался ответ на задание, то списать попытку
        # если ожиался ник или фото - не списывать
        is_expire = (user.state_expires_at is not None 
                     and user.state_expires_at < datetime.now(timezone.utc))
        # если он в статусе ожидания ответа, то сбросим попытку 
        if is_expire and user.user_state in (S.USER_WAITING_SIMPLE_ANSWER, S.USER_WAITING_TEST_ANSWER):
            if not user.state_point_id:
                return (True, "Произошла ошибка при сбросе статуса, обратись к админу (reset_if_expired)") 
            result = await pls.failed_point(user.user_id, user.state_point_id, user.current_game_id)
            if result["type"] == "failed":
                return (True, "К сожалению, ты не успел дать ответ, "
                            "и последняя попытка сгорела. Больше ответы по этой точке не принимаются.") 
            return (True, f"К сожалению, ты не успел дать ответ, но у тебя еще есть {result["left_attempts"]}. ")

        if is_expire and user.user_state == S.USER_WAITING_NICKNAME:
            await self.set_free_state(user.user_id, user.current_game_id)
            return (True, "К сожалению, ты не успел ввести новый ник, чтобы попробовать еще раз, воспльзуйся меню." )
        
        if is_expire and user.user_state == S.USER_WAITING_PHOTO:
            await self.set_free_state(user.user_id, user.current_game_id)
            return (True, "К сожалению, ты не успел отправить фото, чтобы отправить еще раз, ввевди снова код точки.")
        
        return False, None   #если не надо сбрасывать, НЕТ
  
    

