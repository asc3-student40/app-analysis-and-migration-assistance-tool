import pytest

from app.agents.repository_analysis_agent import RepositoryAnalysisAgent, SYSTEM_PROMPT
from app.models.schema import ArchitectureDoc


class FakeResponses:
    def __init__(self, outputs: list[str]) -> None:
        self.outputs = outputs
        self.calls = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        output_text = self.outputs.pop(0) if self.outputs else ""
        return type("Response", (), {"output_text": output_text})()


class FakeClient:
        def __init__(self, outputs: list[str]) -> None:
                self.responses = FakeResponses(outputs)


VALID_ARCHITECTURE_JSON = """
{
    "app_name": "ride-sharing-app",
    "overview": "Ride sharing platform for riders and drivers.",
    "tech_stack_summary": ["FastAPI", "PostgreSQL"],
    "functional_description": "Supports trip booking and dispatch.",
    "service_composition": ["API service", "Matching service"],
    "interaction_patterns": ["Synchronous API calls"],
    "data_flow": ["1. Client calls API", "2. Matching service assigns driver"],
    "architecture_summary": "Layered service-based architecture.",
    "key_inferences": ["Backend is Python-based"],
    "uncertainties": ["Queueing infrastructure not explicit"],
    "mermaid_diagram": "flowchart LR\\nClient-->API\\nAPI-->Matcher"
}
""".strip()


def test_agent_calls_openai_with_structured_prompt() -> None:
    client = FakeClient(
        [
            '{"thought":"Need architecture synthesis","action":"synthesize_architecture","input":{}}',
            VALID_ARCHITECTURE_JSON,
            '{"thought":"Synthesis complete","action":"final_answer","input":{}}',
        ]
    )
    agent = RepositoryAnalysisAgent(client=client)

    result = agent.generate_architecture_document(
        {"team": "cloud-mins-demo/ride-sharing-app-team", "results": []},
        ["# Ride service"],
    )

    decision_call = client.responses.calls[0]
    synth_call = client.responses.calls[1]
    assert isinstance(result, ArchitectureDoc)
    assert result.app_name == "ride-sharing-app"
    assert decision_call["model"] == agent.model
    assert decision_call["temperature"] == 0
    assert decision_call["input"][0] == {"role": "system", "content": SYSTEM_PROMPT}
    assert synth_call["model"] == agent.model
    assert "Structured tech stack JSON" in synth_call["input"][1]["content"]
    assert "# Ride service" in synth_call["input"][1]["content"]


def test_agent_raises_when_generation_returns_empty_output() -> None:
    agent = RepositoryAnalysisAgent(client=FakeClient(["", "", "", "", "", ""]))

    with pytest.raises(RuntimeError, match="did not converge"):
        agent.generate_architecture_document({"team": "example/team"}, ["docs"])


def test_agent_retries_once_when_output_is_not_valid_json() -> None:
    client = FakeClient(
        [
            '{"thought":"Need architecture synthesis","action":"synthesize_architecture","input":{}}',
            "not-json",
            VALID_ARCHITECTURE_JSON,
            '{"thought":"Done","action":"final_answer","input":{}}',
        ]
    )
    agent = RepositoryAnalysisAgent(client=client)

    result = agent.generate_architecture_document({"team": "example/team"}, ["docs"])

    assert result.app_name == "ride-sharing-app"
    assert len(client.responses.calls) == 4


def test_agent_falls_back_when_action_is_invalid_after_retry() -> None:
    client = FakeClient(
        [
            '{"thought":"Try unknown","action":"unknown_tool","input":{}}',
            '{"thought":"Still unknown","action":"unknown_tool","input":{}}',
        ]
    )
    agent = RepositoryAnalysisAgent(client=client)

    with pytest.raises(RuntimeError, match="did not converge"):
        agent.generate_architecture_document({"team": "example/team"}, ["docs"])


def test_repository_fallback_logs_guardrail_escalation(capsys) -> None:
    client = FakeClient(
        [
            '{"thought":"Try unknown","action":"unknown_tool","input":{}}',
            '{"thought":"Still unknown","action":"unknown_tool","input":{}}',
        ]
    )
    agent = RepositoryAnalysisAgent(client=client)

    with pytest.raises(RuntimeError, match="did not converge"):
        agent.generate_architecture_document({"team": "example/team"}, ["docs"])

    captured = capsys.readouterr()
    assert "[guardrail] stage=orchestration decision=escalate reason=nonconverged_analysis" in captured.out


def test_repository_agent_constructs_pydantic_ai_handle(monkeypatch) -> None:
    sentinel = object()

    def fake_build_agent_handle(**kwargs):
        assert kwargs["output_type"].__name__ == "ArchitectureDoc"
        return sentinel

    monkeypatch.setattr("app.agents.repository_analysis_agent.build_agent_handle", fake_build_agent_handle)

    agent = RepositoryAnalysisAgent(client=FakeClient([]))

    assert agent._architecture_synthesis_agent is sentinel


def test_repository_recovers_missing_payload_after_final_answer(monkeypatch) -> None:
    client = FakeClient(
        [
            '{"thought":"I am done","action":"final_answer","input":{}}',
        ]
    )
    agent = RepositoryAnalysisAgent(client=client)

    monkeypatch.setattr(
        agent,
        "_synthesize_architecture_payload",
        lambda _client, _agent_input: ArchitectureDoc.model_validate_json(VALID_ARCHITECTURE_JSON).model_dump(),
    )

    result = agent.generate_architecture_document({"team": "example/team"}, ["docs"])

    assert result.app_name == "ride-sharing-app"


def test_repository_tool_call_error_recovers_via_tool_fallback(monkeypatch) -> None:
    client = FakeClient(
        [
            '{"thought":"Need architecture synthesis","action":"synthesize_architecture","input":{}}',
            '{"thought":"Done","action":"final_answer","input":{}}',
        ]
    )
    agent = RepositoryAnalysisAgent(client=client)

    calls = {"count": 0}
    valid_payload = ArchitectureDoc.model_validate_json(VALID_ARCHITECTURE_JSON).model_dump()

    def flaky_synthesis(_client, _agent_input):
        calls["count"] += 1
        if calls["count"] == 1:
            raise RuntimeError("transient synthesis failure")
        return valid_payload

    monkeypatch.setattr(agent, "_synthesize_architecture_payload", flaky_synthesis)

    result = agent.generate_architecture_document({"team": "example/team"}, ["docs"])

    assert result.app_name == "ride-sharing-app"
    assert calls["count"] == 2