import pytest

from platform_quality.common import ComponentError, canonical, read_json, sha, stamp


def test_deterministic_hash_timestamps_and_bounded_input(tmp_path):
    assert sha(b"abc") == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
    assert canonical({"b": 1, "a": 2}) == '{"a":2,"b":1}'
    assert stamp("2026-01-01T05:30:00+05:30") == "2026-01-01T00:00:00.000000Z"
    with pytest.raises(ValueError):
        stamp("2026-01-01")
    path = tmp_path / "input.json"
    path.write_text('{"value":1}')
    assert read_json(path) == {"value": 1}
    with pytest.raises(ComponentError):
        read_json(path, 2)
