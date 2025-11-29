# app/services/dto.py
from dataclasses import dataclass
from typing import Optional
from datetime import datetime

@dataclass
class UserModel:
    user_id: int
    tg_username: Optional[str] = None
    user_nickname: str
    current_game_id: Optional[int] = None
    user_state: str    
    state_point_id: Optional[int] = None
    state_expires_at: Optional[datetime] = None
    fail_attempts: int
    solved_points: int
    total_score: int
    is_new: bool
    is_nickname_set: bool