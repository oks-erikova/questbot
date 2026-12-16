from aiogram import Router

from app.utils.is_admin import IsAdmin
from .admin import router as admin_router
from .start_stop_game import router as start_stop_game_router
from .admin_broadcast import router as admin_broadcast_router
from .amin_pending import router as amin_pending_router
from .admin_show_results import router as admin_show_results

router = Router()

router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())

router.include_router(admin_router)
router.include_router(start_stop_game_router)
router.include_router(admin_broadcast_router)
router.include_router(amin_pending_router)
router.include_router(admin_show_results)

