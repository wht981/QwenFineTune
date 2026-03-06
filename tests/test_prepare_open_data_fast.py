from scripts.prepare_open_data_fast import bbox_to_click


def test_bbox_to_click_normalized() -> None:
    x, y = bbox_to_click([0.1, 0.2, 0.3, 0.4])
    assert x == 200
    assert y == 300


def test_bbox_to_click_absolute() -> None:
    x, y = bbox_to_click([100, 200, 300, 400])
    assert x == 200
    assert y == 300
