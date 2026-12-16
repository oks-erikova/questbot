from dataclasses import dataclass
from typing import Optional, Any
from datetime import datetime

@dataclass
class AdminResultsModel:
    place: int
    user_nick: str
    point_count: str
    
    