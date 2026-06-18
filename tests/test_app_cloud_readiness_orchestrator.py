import json

import pytest

from app.pipeline import app_cloud_readiness_orchestrator as orchestrator


class FakeAgent:
    def __init__(self) -> None:
        self.calls = []

    def evaluate_app(self, app_name, tech_stack, policy):
        self.calls.append((app_name, tech_stack, policy))
        return {
            "app_name": app_name,
            "summary": {
                "overall_status": "UPGRADES_REQUIRED",
                "summary": "Upgrade Java to 21.",
                "blockers": [],
                "upgrades_required": ["api:Java"],
                "modernization_recommendations": [],
            },
            "repos": [],
        }


def _write_policy(path) -> None:
    path.write_text(json.dumps({"supported_tech": {}, "unsupported_tech": {}}), encoding="utf-8")


def test_load_live_tech_stack_for_team_slug(monkeypatch) -> None:
    monkeypatch.setattr(orchestrator.settings, "GITHUB_ORG", "")
    monkeypatch.setattr(
        orchestrator,
        "fetch_repo_readmes_for_team",
        lambda org_name, team_slug: [{"repo_name": "api", "readme": "# stack"}],
    )
    monkeypatch.setattr(
        orchestrator,
        "extract_tech_stack_hybrid",
        lambda readme: [{"name": "Java", "version": "17"}],
    )

    payload = orchestrator.load_live_tech_stack("cloud-mins-demo/ride-sharing-app-team")

    assert payload["team"] == "cloud-mins-demo/ride-sharing-app-team"
    assert payload["results"] == [{"repo_name": "api", "tech_stack": [{"name": "Java", "version": "17"}]}]


def test_load_live_tech_stack_uses_env_org_for_plain_team_slug(monkeypatch) -> None:
    monkeypatch.setattr(orchestrator.settings, "GITHUB_ORG", "cloud-mins-demo")
    monkeypatch.setattr(
        orchestrator,
        "fetch_repo_readmes_for_team",
        lambda org_name, team_slug: [{"repo_name": "api", "readme": "# stack"}],
    )
    monkeypatch.setattr(
        orchestrator,
        "extract_tech_stack_hybrid",
        lambda readme: [{"name": "FastAPI", "version": "0.115"}],
    )

    payload = orchestrator.load_live_tech_stack("ride-sharing-app-team")

    assert payload["team"] == "cloud-mins-demo/ride-sharing-app-team"
    assert payload["results"] == [{"repo_name": "api", "tech_stack": [{"name": "FastAPI", "version": "0.115"}]}]


def test_load_live_tech_stack_falls_back_to_org_lookup_when_env_org_missing(monkeypatch) -> None:
    monkeypatch.setattr(orchestrator.settings, "GITHUB_ORG", "")
    monkeypatch.setattr(
        orchestrator,
        "fetch_repo_readmes_for_org",
        lambda org_name: [{"repo_name": "api", "readme": "# stack"}],
    )
    monkeypatch.setattr(
        orchestrator,
        "extract_tech_stack_hybrid",
        lambda readme: [{"name": "FastAPI", "version": None}],
    )

    payload = orchestrator.load_live_tech_stack("cloud-mins-demo")

    assert payload["team"] == "cloud-mins-demo"
    assert payload["results"] == [{"repo_name": "api", "tech_stack": [{"name": "FastAPI", "version": None}]}]


def test_run_app_cloud_readiness_saves_output(tmp_path, monkeypatch) -> None:
    output_dir = tmp_path / "output"
    policy_path = tmp_path / "cloud_requirements.json"
    _write_policy(policy_path)

    monkeypatch.setattr(
        orchestrator,
        "load_live_tech_stack",
        lambda team_name: {"team": "cloud-mins-demo/ride-sharing-app-team", "results": []},
    )

    agent = FakeAgent()
    result = orchestrator.run_app_cloud_readiness(
        "cloud-mins-demo/ride-sharing-app-team",
        agent=agent,
        output_dir=output_dir,
        policy_path=policy_path,
    )

    assert result["summary"]["overall_status"] == "UPGRADES_REQUIRED"
    output_file = output_dir / "ride-sharing-app_cloud_readiness.json"
    assert output_file.exists()
    assert json.loads(output_file.read_text(encoding="utf-8"))["app_name"] == "ride-sharing-app"
    assert agent.calls[0][0] == "ride-sharing-app"


def test_run_app_cloud_readiness_raises_for_live_extraction_failure(tmp_path, monkeypatch) -> None:
    policy_path = tmp_path / "cloud_requirements.json"
    _write_policy(policy_path)
    monkeypatch.setattr(
        orchestrator,
        "load_live_tech_stack",
        lambda team_name: (_ for _ in ()).throw(RuntimeError("No repositories found for 'cloud-mins-demo/missing-team'.")),
    )

    with pytest.raises(RuntimeError, match="No repositories found"):
        orchestrator.run_app_cloud_readiness("cloud-mins-demo/missing-team", policy_path=policy_path)


def test_run_app_cloud_readiness_raises_for_missing_policy(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(
        orchestrator,
        "load_live_tech_stack",
        lambda team_name: {"team": "cloud-mins-demo/ride-sharing-app-team", "results": []},
    )

    with pytest.raises(FileNotFoundError, match="Policy JSON not found"):
        orchestrator.run_app_cloud_readiness(
            "cloud-mins-demo/ride-sharing-app-team",
            policy_path=tmp_path / "missing-policy.json",
        )
