# app/services/dto.py
from dataclasses import dataclass
from typing import Optional
from datetime import datetime

@dataclass
class UserModel:
    user_id: int    
    user_nickname: str    
    user_state: str   
    fail_attempts: int
    solved_points: int
    total_score: int
    is_new: bool
    is_nickname_set: bool
    current_game_id: Optional[int] = None
    tg_username: Optional[str] = None
    state_point_id: Optional[int] = None
    state_expires_at: Optional[datetime] = None