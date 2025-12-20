from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from app.config import Settings
from app.handlers import user, admin
from app.middlewares.user_context import UserContextMiddleware


def create_bot_and_dispatcher(settings: Settings) -> tuple[Bot, Dispatcher]:
    bot = Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )

    dp = Dispatcher()

    mw = UserContextMiddleware()
    #dp.message.middleware(mw)
    #dp.callback_query.middleware(mw)

    dp.update.middleware(mw)
    
    dp.include_router(user.router)
    dp.include_router(admin.router)
    
    return bot, dp