from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class ActionType(str, Enum):
    CLICK = "click"
    LONG_PRESS = "long_press"
    INPUT_TEXT = "input_text"
    SCROLL = "scroll"
    NAVIGATE_BACK = "navigate_back"


def normalize_coordinate(value: int, max_value: int) -> int:
    if max_value <= 0:
        raise ValueError("max_value must be positive")
    clamped = max(0, min(value, max_value))
    return round((clamped / max_value) * 1000)


def denormalize_coordinate(value_0_1000: int, max_value: int) -> int:
    if max_value <= 0:
        raise ValueError("max_value must be positive")
    clamped = max(0, min(value_0_1000, 1000))
    return round((clamped / 1000) * max_value)


@dataclass(frozen=True)
class Action:
    action: ActionType
    x: int | None = None
    y: int | None = None
    text: str | None = None
    direction: str | None = None
