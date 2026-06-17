import pytest

from app.pipeline.parallel_assessment_orchestrator import run_parallel_assessment_via_mcp


class FakeServer:
    def __init__(self) -> None:
        self.calls = []

    def call_tool(self, tool_name: str, arguments: dict):
        self.calls.append((tool_name, arguments))
        if tool_name == "run_repository_analysis":
            return "# Overview"
        if tool_name == "run_app_cloud_readiness":
            return {
                "app_name": "ride-sharing-app",
                "summary": {
                    "overall_status": "UPGRADES_REQUIRED",
                    "summary": "Upgrade Java to 21.",
                    "blockers": [],
                    "upgrades_required": ["api:Java"],
                    "modernization_recommendations": [],
                },
                "repos": [],
            }
        raise KeyError(tool_name)


def test_run_parallel_assessment_via_mcp_returns_both_outputs() -> None:
    server = FakeServer()

    payload = run_parallel_assessment_via_mcp("cloud-mins-demo/ride-sharing-app-team", server=server)

    assert payload["team_name"] == "cloud-mins-demo/ride-sharing-app-team"
    assert payload["request_id"].startswith("assessment-")
    assert payload["architecture_analysis"] == "# Overview"
    assert payload["cloud_readiness"]["summary"]["overall_status"] == "UPGRADES_REQUIRED"
    assert isinstance(payload["logs"], list)
    assert {name for name, _ in server.calls} == {"run_repository_analysis", "run_app_cloud_readiness"}


def test_run_parallel_assessment_via_mcp_rejects_blank_team_name() -> None:
    with pytest.raises(ValueError, match="Team name is required"):
        run_parallel_assessment_via_mcp("   ", server=FakeServer())
