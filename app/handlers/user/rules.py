from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

from app.config import settings

from app.models.user_model import UserModel
from app.constants.states import States as S

router = Router()


#обработка команды /rules
@router.message(Command("rules"))
async def cmd_rules(message: Message, user: UserModel):    
    rules_text = (
        "📜 <b>Правила новогоднего квеста</b> ☃️✨\n\n"
        "По всему кафе спрятаны маленькие снеговички ❄️\n"
        "У каждого из них носик особого цвета — будь внимателен 🎯\n\n"
        "🔴 <b>Красный нос</b> — <u>подарит тебе балл</u> 🎁\n"
        "🔵 <b>Голубой нос</b> — <u>заберёт один балл</u> 🧊\n"
        "🟡 <b>Жёлтый нос</b> — может <u>как прибавить, так и отнять балл</u> 😱\n\n"        
        "Удачи! ☃️❤️"
    )
    
    await message.answer(rules_text, parse_mode="HTML")
