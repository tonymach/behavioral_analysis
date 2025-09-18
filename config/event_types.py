"""
Event type definitions matching the C# EventLogger.
Centralized location for all event type mappings.
"""

from enum import IntEnum

class EventType(IntEnum):
    """Event type enumeration matching C# EventLogger"""
    GAME_START = 0
    GAME_END = 1
    SESSION_START = 2
    SESSION_END = 3
    OBJECT_MOVE_START = 4  # User starts moving an object
    OBJECT_MOVE = 5         # Continuous object position updates
    OBJECT_MOVE_END = 6     # User releases/stops moving object
    BIRD_RETURN = 7
    CUSTOM_EVENT = 8
    DEVICE_STATS = 9        # Device telemetry (head/controller/eye tracking)
    TASK_UPDATE = 10        # New task presented to user
    CORRECT_PLACEMENT = 11  # Correct bird/object placement
    INCORRECT_PLACEMENT = 12  # Incorrect placement
    SCORE_CHANGE = 13
    MULTIPLIER_CHANGE = 14
    GAME_STATE_UPDATE = 15
    TANDEM_WALKING_START = 16
    TANDEM_WALKING_END = 17
    BUTTON_PRESS = 18       # Controller button press (including menu)
    # Assessment events
    BLOCK_START = 19
    BLOCK_END = 20
    REST_START = 21
    REST_END = 22
    TRIAL_START = 23
    TRIAL_SUCCESS = 24
    TRIAL_ERROR = 25
    HOLD_START = 26
    HOLD_COMPLETE = 27

# Event groups for easier filtering
TASK_EVENTS = [
    EventType.TASK_UPDATE,
    EventType.CORRECT_PLACEMENT,
    EventType.INCORRECT_PLACEMENT,
    EventType.TRIAL_START,
    EventType.TRIAL_SUCCESS,
    EventType.TRIAL_ERROR
]

MOVEMENT_EVENTS = [
    EventType.OBJECT_MOVE_START,
    EventType.OBJECT_MOVE,
    EventType.OBJECT_MOVE_END
]

PERFORMANCE_EVENTS = [
    EventType.CORRECT_PLACEMENT,
    EventType.INCORRECT_PLACEMENT,
    EventType.SCORE_CHANGE,
    EventType.TRIAL_SUCCESS,
    EventType.TRIAL_ERROR
]

SESSION_EVENTS = [
    EventType.SESSION_START,
    EventType.SESSION_END,
    EventType.GAME_START,
    EventType.GAME_END,
    EventType.BLOCK_START,
    EventType.BLOCK_END
]

def get_event_name(event_type):
    """Get human-readable name for event type."""
    if isinstance(event_type, EventType):
        return event_type.name
    elif isinstance(event_type, int):
        try:
            return EventType(event_type).name
        except ValueError:
            return f"UNKNOWN_EVENT_{event_type}"
    else:
        return str(event_type)