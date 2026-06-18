import json

import pytest

from app.tools.policy_tools import (
    list_supported_technologies,
    list_unsupported_technologies,
    load_policy,
)


def test_load_policy_reads_object_json(tmp_path) -> None:
    policy_file = tmp_path / "policy.json"
    policy_file.write_text(json.dumps({"supported_tech": {"Java": {"min_version": "21"}}}), encoding="utf-8")

    result = load_policy(policy_file)

    assert result["supported_tech"]["Java"]["min_version"] == "21"


def test_load_policy_raises_for_missing_file(tmp_path) -> None:
    with pytest.raises(FileNotFoundError, match="Policy JSON not found"):
        load_policy(tmp_path / "missing.json")


def test_load_policy_raises_for_non_object_json(tmp_path) -> None:
    policy_file = tmp_path / "policy.json"
    policy_file.write_text(json.dumps(["not", "an", "object"]), encoding="utf-8")

    with pytest.raises(ValueError, match="Policy JSON must be an object"):
        load_policy(policy_file)


def test_list_supported_technologies_sorts_and_normalizes() -> None:
    policy = {
        "supported_tech": {
            "zeta": {"min_version": " 1.0 "},
            "Alpha": {"min_version": "2.0"},
            123: {"min_version": "9.9"},
            "NoMin": {"min_version": "   "},
            "BadShape": "invalid",
        }
    }

    result = list_supported_technologies(policy)

    assert result == [
        {"name": "Alpha", "min_version": "2.0"},
        {"name": "BadShape", "min_version": None},
        {"name": "NoMin", "min_version": None},
        {"name": "zeta", "min_version": "1.0"},
    ]


def test_list_supported_technologies_handles_partial_data() -> None:
    assert list_supported_technologies({"supported_tech": []}) == []
    assert list_supported_technologies({}) == []


def test_list_unsupported_technologies_sorts_and_normalizes() -> None:
    policy = {
        "unsupported_tech": {
            "zeta": {"reason": " legacy "},
            "Alpha": {"reason": "deprecated"},
            123: {"reason": "skip"},
            "NoReason": {"reason": "   "},
            "BadShape": "invalid",
        }
    }

    result = list_unsupported_technologies(policy)

    assert result == [
        {"name": "Alpha", "reason": "deprecated"},
        {"name": "BadShape", "reason": None},
        {"name": "NoReason", "reason": None},
        {"name": "zeta", "reason": "legacy"},
    ]


def test_list_unsupported_technologies_handles_partial_data() -> None:
    assert list_unsupported_technologies({"unsupported_tech": []}) == []
    assert list_unsupported_technologies({}) == []
