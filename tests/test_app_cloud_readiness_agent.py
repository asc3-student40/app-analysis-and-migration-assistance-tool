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


def _build_agent(enable_orchestration: bool = False) -> AppCloudReadinessAgent:
    registry = ToolRegistry()
    registry.register("check_tech_support", check_tech_support)
    registry.register("get_minimum_version", get_minimum_version)
    registry.register("compare_versions", compare_versions)
    registry.register("generate_recommendation", generate_recommendation)
    registry.register("get_unsupported_reason", get_unsupported_reason)
    return AppCloudReadinessAgent(tool_registry=registry, enable_orchestration=enable_orchestration)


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
    assert "NEEDS_ANALYSIS" in result["summary"]["summary"]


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
    monkeypatch.setattr("app.agents.app_cloud_readiness_agent.settings.OPENAI_API_KEY", "test-key")
    agent = _build_agent()
    agent.client = _FakeClient(
        [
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


def test_summary_generation_falls_back_when_output_malformed(monkeypatch) -> None:
    monkeypatch.setattr("app.agents.app_cloud_readiness_agent.settings.OPENAI_API_KEY", "test-key")
    agent = _build_agent()
    agent.client = _FakeClient(["{}", "{}"])

    tech_stack = {
        "team": "cloud-mins-demo/ride-sharing-app-team",
        "results": [{"repo_name": "api", "tech_stack": [{"name": "COBOL", "version": None}]}],
    }

    result = agent.evaluate_app(app_name="ride-sharing-app", tech_stack=tech_stack, policy=POLICY)

    assert result["summary"]["overall_status"] == "NOT_READY"
    assert result["summary"]["blockers"]


def test_cloud_readiness_logs_policy_compare_mode(monkeypatch, capsys) -> None:
    monkeypatch.setattr("app.agents.app_cloud_readiness_agent.settings.OPENAI_API_KEY", "test-key")
    agent = _build_agent(enable_orchestration=True)
    agent.client = _FakeClient(
        [
            '{"overall_status":"UPGRADES_REQUIRED","summary":"Upgrade Java.","blockers":[],"upgrades_required":["api:Java"],"modernization_recommendations":[]}',
        ]
    )

    tech_stack = {
        "team": "cloud-mins-demo/ride-sharing-app-team",
        "results": [{"repo_name": "api", "tech_stack": [{"name": "Java", "version": "17"}]}],
    }

    result = agent.evaluate_app(app_name="ride-sharing-app", tech_stack=tech_stack, policy=POLICY)

    captured = capsys.readouterr()
    assert result["repos"][0]["tech_evaluation"][0]["status"] == "UPGRADE_REQUIRED"
    assert "compare_mode=policy_json_deterministic" in captured.out
    assert "[agent-step=" not in captured.out
