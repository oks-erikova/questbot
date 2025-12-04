from aiogram import Router

from .start import router as start_router
from .inline_buttons import router as inline_buttons_router  # <-
from .nickname import router as nickname_router
from .photo import router as photo_router
from .codeword import router as codeword_router
# from .rules import router as rules_router
# from .results import router as results_router
# ... добавляй остальные
from .any_text import router as any_text_router 
from .fallback import router as fallback_router


router = Router()
router.include_router(start_router)
router.include_router(inline_buttons_router) 
router.include_router(nickname_router)
router.include_router(photo_router)
router.include_router(codeword_router)
# router.include_router(rules_router)
# router.include_router(results_router)
router.include_router(any_text_router)  
router.include_router(fallback_router)  # <-- строго последним