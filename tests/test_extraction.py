from app.extraction import hybrid
from app.extraction.llm_based import _safe_parse_items, extract_tech_stack_llm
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


class _FakeResponses:
    def __init__(self, outputs: list[str]) -> None:
        self.outputs = outputs
        self.calls = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        return type("Response", (), {"output_text": self.outputs.pop(0) if self.outputs else ""})()


class _FakeClient:
    def __init__(self, outputs: list[str]) -> None:
        self.responses = _FakeResponses(outputs)


def test_extract_tech_stack_llm_returns_valid_structured_items(monkeypatch) -> None:
    monkeypatch.setattr("app.extraction.llm_based.settings.OPENAI_API_KEY", "test-key")
    client = _FakeClient(['[{"name":"FastAPI","version":"0.115"}]'])

    result = extract_tech_stack_llm("README", client=client)

    assert result == [{"name": "FastAPI", "version": "0.115"}]


def test_extract_tech_stack_llm_retries_once_on_invalid_payload(monkeypatch) -> None:
    monkeypatch.setattr("app.extraction.llm_based.settings.OPENAI_API_KEY", "test-key")
    client = _FakeClient(["not-json", '[{"name":"PostgreSQL","version":"16"}]'])

    result = extract_tech_stack_llm("README", client=client)

    assert result == [{"name": "PostgreSQL", "version": "16"}]
    assert len(client.responses.calls) == 2


def test_extract_tech_stack_llm_returns_empty_after_retry_failure(monkeypatch) -> None:
    monkeypatch.setattr("app.extraction.llm_based.settings.OPENAI_API_KEY", "test-key")
    client = _FakeClient(["{}", "not-json"])

    result = extract_tech_stack_llm("README", client=client)

    assert result == []
