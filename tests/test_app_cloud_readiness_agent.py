import pytest

from app.agents.app_cloud_readiness_agent import AppCloudReadinessAgent
from app.mcp.tool_registry import ToolRegistry
from app.tools.support_tools import (
    check_tech_support,
    compare_versions,
    generate_recommendation,
    get_minimum_version,
    get_unsupported_reason,
)


POLICY = {
    "supported_tech": {
        "Java": {"min_version": "21"},
        "Spring Boot": {"min_version": "3.3"},
    },
    "unsupported_tech": {
        "COBOL": {"reason": "Legacy modernization required"},
    },
}


DEFAULT_VALID_SUMMARY = (
    '{"overall_status":"READY","summary":"Summary generated.",' 
    '"blockers":[],"upgrades_required":[],"modernization_recommendations":[]}'
)


def _build_agent(enable_orchestration: bool = False, llm_outputs: list[str] | None = None) -> AppCloudReadinessAgent:
    registry = ToolRegistry()
    registry.register("check_tech_support", check_tech_support)
    registry.register("get_minimum_version", get_minimum_version)
    registry.register("compare_versions", compare_versions)
    registry.register("generate_recommendation", generate_recommendation)
    registry.register("get_unsupported_reason", get_unsupported_reason)
    agent = AppCloudReadinessAgent(tool_registry=registry, enable_orchestration=enable_orchestration)
    agent.client = _FakeClient(llm_outputs or [DEFAULT_VALID_SUMMARY])
    return agent


class _FakeResponses:
    def __init__(self, outputs: list[str]) -> None:
        self.outputs = outputs
        self.calls = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        return type("Response", (), {"output_text": self.outputs.pop(0)})()


class _FakeClient:
    def __init__(self, outputs: list[str]) -> None:
        self.responses = _FakeResponses(outputs)


def test_evaluate_app_classifies_per_tech_and_overall_status() -> None:
    agent = _build_agent()
    tech_stack = {
        "team": "cloud-mins-demo/ride-sharing-app-team",
        "results": [
            {
                "repo_name": "api",
                "tech_stack": [
                    {"name": "Java", "version": "17"},
                    {"name": "Spring Boot", "version": "3.3"},
                    {"name": "COBOL", "version": None},
                ],
            }
        ],
    }

    result = agent.evaluate_app(app_name="ride-sharing-app", tech_stack=tech_stack, policy=POLICY)

    assert result["app_name"] == "ride-sharing-app"
    assert result["summary"]["overall_status"] == "NOT_READY"
    statuses = [item["status"] for item in result["repos"][0]["tech_evaluation"]]
    assert statuses == ["UPGRADE_REQUIRED", "PASS", "UNSUPPORTED"]


def test_evaluate_app_aggregate_precedence_unknown_beats_upgrade() -> None:
    agent = _build_agent()
    tech_stack = {
        "team": "cloud-mins-demo/ride-sharing-app-team",
        "results": [
            {
                "repo_name": "api",
                "tech_stack": [
                    {"name": "Java", "version": "17"},
                    {"name": "SomeNewToolX", "version": "1.0"},
                ],
            }
        ],
    }

    result = agent.evaluate_app(app_name="ride-sharing-app", tech_stack=tech_stack, policy=POLICY)

    assert result["summary"]["overall_status"] == "NEEDS_ANALYSIS"
    assert isinstance(result["summary"]["summary"], str) and result["summary"]["summary"]


def test_summary_generation_does_not_mutate_status_fields() -> None:
    agent = _build_agent()
    tech_stack = {
        "team": "cloud-mins-demo/ride-sharing-app-team",
        "results": [
            {"repo_name": "api", "tech_stack": [{"name": "Spring Boot", "version": "3.3"}]},
        ],
    }

    result = agent.evaluate_app(app_name="ride-sharing-app", tech_stack=tech_stack, policy=POLICY)

    assert result["summary"]["overall_status"] == "READY"
    assert result["repos"][0]["tech_evaluation"][0]["status"] == "PASS"
    assert isinstance(result["summary"], dict)
    assert isinstance(result["summary"]["summary"], str) and result["summary"]["summary"]


def test_summary_generation_retries_once_on_invalid_json(monkeypatch) -> None:
    agent = _build_agent(
        llm_outputs=[
            "not-json",
            '{"overall_status":"UPGRADES_REQUIRED","summary":"Upgrade Java.","blockers":[],"upgrades_required":["api:Java"],"modernization_recommendations":[]}',
        ]
    )

    tech_stack = {
        "team": "cloud-mins-demo/ride-sharing-app-team",
        "results": [{"repo_name": "api", "tech_stack": [{"name": "Java", "version": "17"}]}],
    }

    result = agent.evaluate_app(app_name="ride-sharing-app", tech_stack=tech_stack, policy=POLICY)

    assert result["summary"]["overall_status"] == "UPGRADES_REQUIRED"
    assert len(agent.client.responses.calls) == 2


def test_summary_generation_normalizes_list_summary_from_llm() -> None:
    agent = _build_agent(
        llm_outputs=[
            (
                '{"overall_status":"UPGRADES_REQUIRED","summary":["Migration is not blocked.",'
                '"Java upgrade to 21 is required before migration is considered complete."],'
                '"blockers":[],"upgrades_required":"api:Java","modernization_recommendations":null}'
            ),
        ]
    )

    tech_stack = {
        "team": "cloud-mins-demo/ride-sharing-app-team",
        "results": [{"repo_name": "api", "tech_stack": [{"name": "Java", "version": "17"}]}],
    }

    result = agent.evaluate_app(app_name="ride-sharing-app", tech_stack=tech_stack, policy=POLICY)

    assert result["summary"]["overall_status"] == "UPGRADES_REQUIRED"
    assert result["summary"]["summary"] == (
        "Migration is not blocked. Java upgrade to 21 is required before migration is considered complete."
    )
    assert result["summary"]["upgrades_required"] == ["api:Java"]
    assert result["summary"]["modernization_recommendations"] == []
    assert len(agent.client.responses.calls) == 1


def test_summary_generation_raises_when_output_malformed_after_retry() -> None:
    agent = _build_agent(llm_outputs=["{}", "{}"])

    tech_stack = {
        "team": "cloud-mins-demo/ride-sharing-app-team",
        "results": [{"repo_name": "api", "tech_stack": [{"name": "COBOL", "version": None}]}],
    }

    with pytest.raises(RuntimeError, match="summary generation failed"):
        agent.evaluate_app(app_name="ride-sharing-app", tech_stack=tech_stack, policy=POLICY)


def test_summary_generation_requires_openai_key_when_no_client(monkeypatch) -> None:
    monkeypatch.setattr("app.agents.app_cloud_readiness_agent.settings.OPENAI_API_KEY", "")
    registry = ToolRegistry()
    registry.register("check_tech_support", check_tech_support)
    registry.register("get_minimum_version", get_minimum_version)
    registry.register("compare_versions", compare_versions)
    registry.register("generate_recommendation", generate_recommendation)
    registry.register("get_unsupported_reason", get_unsupported_reason)
    agent = AppCloudReadinessAgent(tool_registry=registry)

    tech_stack = {
        "team": "cloud-mins-demo/ride-sharing-app-team",
        "results": [{"repo_name": "api", "tech_stack": [{"name": "Java", "version": "17"}]}],
    }

    with pytest.raises(RuntimeError, match="OPENAI_API_KEY is required"):
        agent.evaluate_app(app_name="ride-sharing-app", tech_stack=tech_stack, policy=POLICY)


def test_cloud_readiness_logs_policy_compare_mode(capsys) -> None:
    agent = _build_agent(
        enable_orchestration=True,
        llm_outputs=[
            '{"overall_status":"UPGRADES_REQUIRED","summary":"Upgrade Java.","blockers":[],"upgrades_required":["api:Java"],"modernization_recommendations":[]}',
        ],
    )

    tech_stack = {
        "team": "cloud-mins-demo/ride-sharing-app-team",
        "results": [{"repo_name": "api", "tech_stack": [{"name": "Java", "version": "17"}]}],
    }

    result = agent.evaluate_app(app_name="ride-sharing-app", tech_stack=tech_stack, policy=POLICY)

    captured = capsys.readouterr()
    assert result["repos"][0]["tech_evaluation"][0]["status"] == "UPGRADE_REQUIRED"
    assert "compare_mode=policy_json_deterministic" in captured.out
    assert "llm_summary=required" in captured.out
    assert "[agent-step=" in captured.out
    assert "action=check_tech_support" in captured.out


def test_cloud_readiness_tool_failure_uses_partial_fallback_recommendation(monkeypatch) -> None:
    agent = _build_agent()

    original_invoke = agent.tool_registry.invoke

    def flaky_invoke(name, *args, **kwargs):
        if name == "generate_recommendation":
            raise RuntimeError("tool unavailable")
        return original_invoke(name, *args, **kwargs)

    monkeypatch.setattr(agent.tool_registry, "invoke", flaky_invoke)

    tech_stack = {
        "team": "cloud-mins-demo/ride-sharing-app-team",
        "results": [{"repo_name": "api", "tech_stack": [{"name": "Java", "version": "17"}]}],
    }

    result = agent.evaluate_app(app_name="ride-sharing-app", tech_stack=tech_stack, policy=POLICY)

    recommendation = result["repos"][0]["tech_evaluation"][0]["recommendation"]
    assert "Partial Recommendation" in recommendation


def test_cloud_readiness_unknown_status_logs_guardrail_escalation(capsys) -> None:
    agent = _build_agent()
    tech_stack = {
        "team": "cloud-mins-demo/ride-sharing-app-team",
        "results": [
            {"repo_name": "api", "tech_stack": [{"name": "SomeNewToolX", "version": "1.0"}]},
        ],
    }

    result = agent.evaluate_app(app_name="ride-sharing-app", tech_stack=tech_stack, policy=POLICY)

    captured = capsys.readouterr()
    assert result["summary"]["overall_status"] == "NEEDS_ANALYSIS"
    assert "[guardrail] stage=policy decision=escalate reason=unknown_technology_detected" in captured.out


def test_cloud_readiness_agent_constructs_pydantic_ai_handle(monkeypatch) -> None:
    sentinel = object()

    def fake_build_agent_handle(**kwargs):
        assert kwargs["output_type"] is str
        return sentinel

    monkeypatch.setattr("app.agents.app_cloud_readiness_agent.build_agent_handle", fake_build_agent_handle)

    agent = _build_agent()

    assert agent._summary_agent is sentinel


@pytest.mark.parametrize(
    "failing_tool",
    [
        "check_tech_support",
        "get_unsupported_reason",
        "generate_recommendation",
        "get_minimum_version",
        "compare_versions",
    ],
)
def test_cloud_readiness_has_fallback_for_each_tool_call(monkeypatch, failing_tool: str) -> None:
    agent = _build_agent()
    original_invoke = agent.tool_registry.invoke

    def flaky_invoke(name, *args, **kwargs):
        if name == failing_tool:
            raise RuntimeError(f"forced failure for {name}")
        return original_invoke(name, *args, **kwargs)

    monkeypatch.setattr(agent.tool_registry, "invoke", flaky_invoke)

    tech_stack = {
        "team": "cloud-mins-demo/ride-sharing-app-team",
        "results": [
            {
                "repo_name": "api",
                "tech_stack": [
                    {"name": "Java", "version": "17"},
                    {"name": "COBOL", "version": None},
                ],
            }
        ],
    }

    result = agent.evaluate_app(app_name="ride-sharing-app", tech_stack=tech_stack, policy=POLICY)

    assert result["app_name"] == "ride-sharing-app"
    assert isinstance(result["summary"], dict)
    assert isinstance(result["repos"], list)
