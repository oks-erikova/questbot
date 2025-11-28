from enum import StrEnum

class PointsTypes(StrEnum):
    POINT_TYPE_SIMPLE = "text"
    POINT_TYPE_TEST = "text"
    POINT_TYPE_TASK = "text"
    POINT_TYPE_PHOTO = "photo"
    POINT_TYPE_COMMAND = "command"
    POINT_TYPE_CODEWORD = "command"
    POINT_TYPE_INLINE_COMMAND = "inline_command"
    
   