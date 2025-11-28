from enum import StrEnum

class States(StrEnum):
    USER_WAITING_NICKNAME = "waiting_nickname"
    USER_FREE = "free"
    USER_WAITING_SIMPLE_ANSWER = "waiting_simple_answer"
    USER_WAITING_TEST_ANSWER = "waiting_test_answer"
    USER_WAITING_PHOTO = "waiting_photo"
    USER_BLOCKED = "blocked"
    GAME_ACTIVE = "active"
    GAME_PLANNED = "planned"
    GAME_ENDED = "ENDED"
    USER_POINT_ACTIVATED = "activated"
    USER_POINT_WAITING = "waiting"
    USER_POINT_SOLVED = "solved"
    USER_POINT_FAILED = "failed"
    USER_POINT_PENDING_APPROVE = "pending_approve"

   