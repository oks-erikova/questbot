from datetime import datetime, timedelta, timezone
from asyncpg import Record

from app.db.repositories.users_repo import UsersRepo
from app.constants.states import States as S

class UsersService:
    def __init__(self):
        self.repo = UsersRepo()

    # получить или создать пользователя в БД    
    async def get_or_create_user(self, tg_user) -> tuple[Record, bool]:        
        user_id = tg_user.id

        # пытаемся найти пользака, если он уже есть, 
        # то передаем его данные и что он не новый
        user = await self.repo.get_user(user_id)
        if user:
            return user, False, False
        
        # если его еще нет, то создаем нового  

        # определим для него игровой ник
        if tg_user.username:
            tg_username = tg_user.username  # если заполнено юзер нейм, его возьмем
        else:
            # если username нет — берём имя 
            name = (tg_user.full_name or tg_user.first_name or "").strip()
            if name:
                tg_username = name
            else:
                # если даже имени нет — берем id
                tg_username = f"id{user_id}"
        
        # записываем пользака в БД
        await self.repo.create_user(user_id, tg_username)
        # проставим ему статус free
        await self.repo.upsert_state(user_id, 1,  S.USER_FREE,0,  None, None)

        # поменяем для пользователя ник
        is_nickname_set = await self.change_nickname(user_id, tg_username)

        # и возвращаем его и признак, что он новый
        # получаем пользователя еще раз, уже итогового и возвращаем его
        user = await self.repo.get_user(user_id)
        return user, True, is_nickname_set   

    # сменить ник юзера
    async def change_nickname(self, user_id: int, new_nickname: str) -> bool:
        return await self.repo.update_nickname(user_id, new_nickname)        

    # метод для установки статуса ожидания никнейма
    async def set_waiting_nickname(self, user_id: int, ttl_minutes: int = 5):
        # подсчитаем дату 
        expires = datetime.now(timezone.utc) + timedelta(minutes=ttl_minutes) 
        await self.repo.set_state(user_id, S.USER_WAITING_NICKNAME, None, expires)

    # очисить статус юзера
    async def clear_state(self, user_id: int):
        await self.repo.set_state(user_id, S.USER_FREE, None, None)

    # увеличить счетчки некорректных попыток
    async def add_fail_attempt(self, user_id: int, game_id: int):
        await self.repo.upsert_state(user_id, game_id,  None,1,  None, None)

    # проверим, не прошло ли время ожидания ответа 
    #async def is_state_expired(self, user: Record) -> bool:        
    #    exp = user["state_expires_at"]
    #    if not exp:
    #        return False
    #    return exp < datetime.now(timezone.utc)

    # метод проверяет. не надо ли сбросить статус ожидания и сбрасывает если надо
    async def reset_if_expired(self, user: Record) -> bool:
        
        state_expires_at = user["state_expires_at"]
        is_expire = False
        if state_expires_at and state_expires_at < datetime.now(timezone.utc):
            is_expire = True               
        
        # если юзер не свободен и у него уже настало время сброса, то сбрасываем
        if user["user_state"] != S.USER_FREE and is_expire:
            await self.clear_state(user["user_id"])
            return True #если сбросили, ДА
        return False  #если не надо сбрасывать, НЕТ
    
    