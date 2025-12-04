from dataclasses import dataclass
from typing import Optional
from datetime import datetime

@dataclass
class UserPointModel:
    user_id: int    
    point_id: int
    game_id: int
    user_point_state: str
    user_point_score: int
    attempts_left: int
    is_taken: bool    
    data_for_approve: Optional[str] = None
    
    
   

