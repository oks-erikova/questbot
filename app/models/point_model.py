from dataclasses import dataclass
from typing import Optional, Any
from datetime import datetime

@dataclass
class PointModel:
    point_id: int
    point_code: str
    point_type: str
    score_take: int
    score_solve: int
    max_attempts: int
    wait_ttl_sec: int
    question_text: Optional[str] = None
    question_image_url: Optional[str] = None
    point_options: Optional[dict[str, str]] = None
    required_points: Optional[dict[str, str]] = None
    correct_answer: Optional[str] = None
    message_answer: Optional[str] = None
    confirmation_required: bool = True
    