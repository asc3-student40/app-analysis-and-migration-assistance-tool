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


def _build_agent() -> AppCloudReadinessAgent:
    registry = ToolRegistry()
    registry.register("check_tech_support", check_tech_support)
    registry.register("get_minimum_version", get_minimum_version)
    registry.register("compare_versions", compare_versions)
    registry.register("generate_recommendation", generate_recommendation)
    registry.register("get_unsupported_reason", get_unsupported_reason)
    return AppCloudReadinessAgent(tool_registry=registry)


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
    assert result["overall_status"] == "NOT_READY"
    statuses = [item["status"] for item in result["repos"][0]["tech_evaluation"]]
    assert statuses == ["UPGRADE_REQUIRED", "PASS", "REWRITE_REQUIRED"]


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

    assert result["overall_status"] == "NEEDS_ANALYSIS"
    assert "NEEDS_ANALYSIS" in result["summary"]


def test_summary_generation_does_not_mutate_status_fields() -> None:
    agent = _build_agent()
    tech_stack = {
        "team": "cloud-mins-demo/ride-sharing-app-team",
        "results": [
            {"repo_name": "api", "tech_stack": [{"name": "Spring Boot", "version": "3.3"}]},
        ],
    }

    result = agent.evaluate_app(app_name="ride-sharing-app", tech_stack=tech_stack, policy=POLICY)

    assert result["overall_status"] == "READY"
    assert result["repos"][0]["tech_evaluation"][0]["status"] == "PASS"
    assert isinstance(result["summary"], str) and result["summary"]
