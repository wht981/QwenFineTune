from android_gui_agent.dataset.action_space import (
    ActionType,
    denormalize_coordinate,
    normalize_coordinate,
)


def test_action_count() -> None:
    assert len(ActionType) == 5


def test_normalize_roundtrip() -> None:
    x = normalize_coordinate(540, 1080)
    assert x == 500
    assert denormalize_coordinate(x, 1080) == 540
