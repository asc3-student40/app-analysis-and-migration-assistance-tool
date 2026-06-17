from app.extraction import hybrid
from app.extraction.llm_based import _safe_parse_items
from app.extraction.rule_based import extract_tech_stack_rule_based


def test_rule_based_extraction_prefers_relevant_sections() -> None:
    readme = """
# Example Service

This repository mentions Java outside the target section.

## Tech Stack
- FastAPI 0.115
- Docker version 27
- PostgreSQL

## Notes
- React is not part of the tech stack here.
"""

    results = extract_tech_stack_rule_based(readme)

    assert results == [
        {"name": "PostgreSQL", "version": None},
        {"name": "FastAPI", "version": "0.115"},
        {"name": "Docker", "version": "27"},
    ]


def test_hybrid_extraction_uses_llm_when_rule_results_are_below_threshold(monkeypatch) -> None:
    monkeypatch.setattr(hybrid, "extract_tech_stack_rule_based", lambda readme: [{"name": "FastAPI", "version": None}])
    monkeypatch.setattr(
        hybrid,
        "extract_tech_stack_llm",
        lambda readme: [
            {"name": "fastapi", "version": "0.115"},
            {"name": "PostgreSQL", "version": "16"},
        ],
    )

    results = hybrid.extract_tech_stack_hybrid("readme", fallback_threshold=2)

    assert results == [
        {"name": "FastAPI", "version": "0.115"},
        {"name": "PostgreSQL", "version": "16"},
    ]


def test_hybrid_extraction_skips_llm_when_rule_results_meet_threshold(monkeypatch) -> None:
    monkeypatch.setattr(
        hybrid,
        "extract_tech_stack_rule_based",
        lambda readme: [
            {"name": "FastAPI", "version": "0.115"},
            {"name": "PostgreSQL", "version": None},
        ],
    )

    def fail_if_called(readme: str):
        raise AssertionError("LLM fallback should not run when threshold is met")

    monkeypatch.setattr(hybrid, "extract_tech_stack_llm", fail_if_called)

    results = hybrid.extract_tech_stack_hybrid("readme", fallback_threshold=2)

    assert results == [
        {"name": "FastAPI", "version": "0.115"},
        {"name": "PostgreSQL", "version": None},
    ]


def test_safe_parse_items_normalizes_valid_llm_json() -> None:
    raw_content = '[{"name": " FastAPI ", "version": " 0.115 "}, {"name": "Invalid", "version": 123}, "skip"]'

    results = _safe_parse_items(raw_content)

    assert results == [{"name": "FastAPI", "version": "0.115"}]


def test_safe_parse_items_returns_empty_list_for_invalid_json() -> None:
    assert _safe_parse_items("not json") == []
