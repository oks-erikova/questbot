from aiogram.fsm.state import StatesGroup, State

class AdminBroadcastStates(StatesGroup):
    waiting_text = State()
    confirm = State()