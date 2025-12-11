from dataclasses import dataclass
from typing import Optional
from datetime import datetime

@dataclass
class UserResultModel:
    user_id: int       
    game_id: int
    activated_points: int
    pending_points: int
    solved_points: int
    failed_points: int
    total_points: int    
    total_score: int
    