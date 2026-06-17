import json
from pathlib import Path
from typing import Any, Optional

from app.agents.app_cloud_readiness_agent import AppCloudReadinessAgent
from app.config import settings
from app.extraction.hybrid import extract_tech_stack_hybrid
from app.github.service import fetch_repo_readmes_for_org, fetch_repo_readmes_for_team
from app.mcp.tool_registry import ToolRegistry
from app.pipeline.repository_analysis_orchestrator import DEFAULT_OUTPUT_DIR
from app.tools.analysis_tools import derive_app_name
from app.tools.policy_tools import load_policy
from app.tools.support_tools import (
    check_tech_support,
    compare_versions,
    generate_recommendation,
    get_minimum_version,
    get_unsupported_reason,
)


DEFAULT_POLICY_PATH = Path(__file__).resolve().parents[1] / "mock_data" / "policies" / "cloud_requirements.json"


def load_live_tech_stack(team_name: str) -> dict[str, Any]:
    query = (team_name or "").strip()
    if not query:
        raise ValueError("Team name is required")

    if "/" in query:
        org_name, team_slug = query.split("/", 1)
        repo_readme_items = fetch_repo_readmes_for_team(org_name=org_name, team_slug=team_slug)
        response_team = f"{org_name}/{team_slug}"
    elif settings.GITHUB_ORG.strip():
        org_name = settings.GITHUB_ORG.strip()
        repo_readme_items = fetch_repo_readmes_for_team(org_name=org_name, team_slug=query)
        response_team = f"{org_name}/{query}"
    else:
        repo_readme_items = fetch_repo_readmes_for_org(query)
        response_team = query

    if not repo_readme_items:
        raise RuntimeError(f"No repositories found for '{response_team}'.")

    results: list[dict[str, Any]] = []
    for item in repo_readme_items:
        readme = item.get("readme") or ""
        tech_stack = extract_tech_stack_hybrid(readme)
        results.append({"repo_name": item.get("repo_name", ""), "tech_stack": tech_stack})

    return {"team": response_team, "results": results}


def run_app_cloud_readiness(
    team_name: str,
    agent: Optional[AppCloudReadinessAgent] = None,
    output_dir: Path = DEFAULT_OUTPUT_DIR,
    policy_path: Path = DEFAULT_POLICY_PATH,
    request_id: str | None = None,
) -> dict[str, Any]:
    tech_stack = load_live_tech_stack(team_name)
    mapped_team = str(tech_stack.get("team") or team_name)
    app_name = derive_app_name(mapped_team)

    policy = load_policy(policy_path)

    registry = ToolRegistry()
    registry.register("check_tech_support", check_tech_support)
    registry.register("get_minimum_version", get_minimum_version)
    registry.register("compare_versions", compare_versions)
    registry.register("generate_recommendation", generate_recommendation)
    registry.register("get_unsupported_reason", get_unsupported_reason)

    readiness_agent = agent or AppCloudReadinessAgent(
        tool_registry=registry,
        enable_orchestration=bool(settings.OPENAI_API_KEY),
        request_id=request_id,
    )
    result = readiness_agent.evaluate_app(app_name=app_name, tech_stack=tech_stack, policy=policy)

    if not isinstance(result, dict):
        raise ValueError("App cloud readiness agent returned an invalid payload")

    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"{app_name}_cloud_readiness.json"
    output_path.write_text(json.dumps(result, indent=2), encoding="utf-8")

    return result
