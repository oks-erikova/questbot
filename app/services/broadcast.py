import asyncio
from dataclasses import dataclass
from aiogram import Bot
from aiogram.exceptions import TelegramForbiddenError, TelegramRetryAfter, TelegramBadRequest, TelegramAPIError

from app.db.repositories.users_repo import UsersRepo

@dataclass
class BroadcastStats:
    total: int
    sent: int
    blocked: int
    failed: int

class BroadcastService:
    def __init__(self):
        self.users_repo = UsersRepo()

    async def broadcast(self, bot: Bot, game_id: int, text: str) -> BroadcastStats:
        user_ids = await self.users_repo.list_user_ids(game_id)

        sent = blocked = failed = 0

        for uid in user_ids:
            try:
                await bot.send_message(uid, text)
                sent += 1

                # лёгкий троттлинг
                await asyncio.sleep(0.05)

            except TelegramRetryAfter as e:
                # FloodWait — подождать и продолжить
                await asyncio.sleep(e.retry_after)
                try:
                    await bot.send_message(uid, text)
                    sent += 1
                except TelegramForbiddenError:
                    blocked += 1
                except Exception:
                    failed += 1

            except TelegramForbiddenError:
                # пользователь заблокировал бота / запретил
                blocked += 1

            except TelegramBadRequest:
                # например, чат недоступен
                failed += 1

            except TelegramAPIError:
                failed += 1

            except Exception:
                failed += 1

        return BroadcastStats(total=len(user_ids), sent=sent, blocked=blocked, failed=failed)