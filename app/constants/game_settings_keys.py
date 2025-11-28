from enum import StrEnum

class GameSettingKey(StrEnum):
    GREETING_NEW_START = "greeting_new_start"
    GREETING_REPEAT_START = "greeting_repeat_start"
    RULES_TEXT = "rules_text"
    NICKNAME_PROMPT = "nickname_prompt"
    GAME_INACTIVE_TEXT = "game_inactive_text"
   