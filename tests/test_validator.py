from pathlib import Path

from android_gui_agent.dataset.validator import load_schema, validate_jsonl


def test_sample_data_validates() -> None:
    schema = load_schema(
        Path("android_gui_agent/dataset/schemas/sft_record.schema.json")
    )
    passed, total, errors = validate_jsonl(
        Path("android_gui_agent/data/sft/sample_data.jsonl"), schema
    )
    assert errors == []
    assert passed == total
    assert total >= 10
