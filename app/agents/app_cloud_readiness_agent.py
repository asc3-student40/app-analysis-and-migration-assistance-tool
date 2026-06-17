import json
from typing import Any

from app.config import settings
from app.mcp.tool_registry import ToolRegistry


SUMMARY_PROMPT = (
    "You are a cloud migration advisor. "
    "Given deterministic readiness evaluation results for an application, "
    "write a concise summary covering: overall decision, key blockers, "
    "required upgrades, and modernization recommendations. "
    "Do not change statuses; explain them."
)


class AppCloudReadinessAgent:
    def __init__(self, tool_registry: ToolRegistry, model: str = "gpt-4.1-mini", client: Any | None = None) -> None:
        self.tool_registry = tool_registry
        self.model = model
        self.client = client

    def evaluate_app(self, app_name: str, tech_stack: dict[str, Any], policy: dict[str, Any]) -> dict[str, Any]:
        repos_input = tech_stack.get("results")
        if not isinstance(repos_input, list):
            raise ValueError("Tech stack payload must include a 'results' array")

        repos_output: list[dict[str, Any]] = []
        all_statuses: list[str] = []

        for repo in repos_input:
            if not isinstance(repo, dict):
                continue
            repo_name = str(repo.get("repo_name") or "")
            tech_items = repo.get("tech_stack")
            if not isinstance(tech_items, list):
                tech_items = []

            evaluations: list[dict[str, Any]] = []
            for item in tech_items:
                if not isinstance(item, dict):
                    continue

                tech_name = item.get("name")
                if not isinstance(tech_name, str) or not tech_name.strip():
                    continue
                normalized_name = tech_name.strip()

                current_version = item.get("version")
                if not isinstance(current_version, str) or not current_version.strip():
                    current_version = None

                support_status = self.tool_registry.invoke("check_tech_support", policy, normalized_name)

                if support_status == "unsupported":
                    reason = self.tool_registry.invoke("get_unsupported_reason", policy, normalized_name)
                    recommendation = self.tool_registry.invoke(
                        "generate_recommendation",
                        {"status": "unsupported", "tech_name": normalized_name, "reason": reason},
                    )
                    status = "REWRITE_REQUIRED"
                    required_version = None
                elif support_status == "unknown":
                    recommendation = self.tool_registry.invoke(
                        "generate_recommendation",
                        {"status": "unknown", "tech_name": normalized_name},
                    )
                    status = "UNKNOWN"
                    required_version = None
                else:
                    required_version = self.tool_registry.invoke("get_minimum_version", policy, normalized_name)
                    comparison = self.tool_registry.invoke(
                        "compare_versions",
                        current_version or "",
                        required_version or "",
                    )

                    if comparison == "pass":
                        status = "PASS"
                        recommendation = self.tool_registry.invoke(
                            "generate_recommendation",
                            {
                                "status": "supported-pass",
                                "tech_name": normalized_name,
                                "queried_version": current_version or required_version,
                            },
                        )
                    else:
                        status = "UPGRADE_REQUIRED"
                        recommendation = self.tool_registry.invoke(
                            "generate_recommendation",
                            {
                                "status": "supported-upgrade",
                                "tech_name": normalized_name,
                                "required_version": required_version,
                            },
                        )

                evaluations.append(
                    {
                        "tech": normalized_name,
                        "current_version": current_version,
                        "required_version": required_version,
                        "status": status,
                        "recommendation": recommendation,
                    }
                )
                all_statuses.append(status)

            repos_output.append({"repo_name": repo_name, "tech_evaluation": evaluations})

        overall_status = self._aggregate_status(all_statuses)
        summary = self._generate_summary(
            app_name=app_name,
            overall_status=overall_status,
            repos_output=repos_output,
            team=str(tech_stack.get("team") or ""),
        )

        return {
            "app_name": app_name,
            "overall_status": overall_status,
            "summary": summary,
            "repos": repos_output,
        }

    @staticmethod
    def _aggregate_status(statuses: list[str]) -> str:
        if any(status == "REWRITE_REQUIRED" for status in statuses):
            return "NOT_READY"
        if any(status == "UNKNOWN" for status in statuses):
            return "NEEDS_ANALYSIS"
        if any(status == "UPGRADE_REQUIRED" for status in statuses):
            return "UPGRADES_REQUIRED"
        return "READY"

    def _generate_summary(
        self,
        app_name: str,
        overall_status: str,
        repos_output: list[dict[str, Any]],
        team: str,
    ) -> str:
        fallback = self._fallback_summary(app_name=app_name, overall_status=overall_status, repos_output=repos_output)

        if not settings.OPENAI_API_KEY:
            return fallback

        client = self.client or self._create_client()
        payload = {
            "app_name": app_name,
            "team": team,
            "overall_status": overall_status,
            "repos": repos_output,
        }

        try:
            response = client.responses.create(
                model=self.model,
                input=[
                    {"role": "system", "content": SUMMARY_PROMPT},
                    {"role": "user", "content": json.dumps(payload, indent=2)},
                ],
                temperature=0,
                max_output_tokens=350,
            )
        except Exception:
            return fallback

        text = (getattr(response, "output_text", None) or "").strip()
        return text or fallback

    @staticmethod
    def _fallback_summary(app_name: str, overall_status: str, repos_output: list[dict[str, Any]]) -> str:
        blockers: list[str] = []
        upgrades: list[str] = []
        unknowns: list[str] = []

        for repo in repos_output:
            repo_name = repo.get("repo_name", "unknown-repo")
            for item in repo.get("tech_evaluation", []):
                tech = item.get("tech", "Unknown")
                status = item.get("status")
                if status == "REWRITE_REQUIRED":
                    blockers.append(f"{repo_name}:{tech}")
                elif status == "UPGRADE_REQUIRED":
                    upgrades.append(f"{repo_name}:{tech}")
                elif status == "UNKNOWN":
                    unknowns.append(f"{repo_name}:{tech}")

        parts = [f"App '{app_name}' overall status is {overall_status}."]
        if blockers:
            parts.append(f"Rewrite required for {len(blockers)} technologies ({', '.join(blockers[:5])}).")
        if upgrades:
            parts.append(f"Upgrades required for {len(upgrades)} technologies ({', '.join(upgrades[:5])}).")
        if unknowns:
            parts.append(f"Further analysis needed for {len(unknowns)} technologies ({', '.join(unknowns[:5])}).")
        return " ".join(parts)

    def _create_client(self) -> Any:
        try:
            from openai import OpenAI
        except ImportError:
            raise RuntimeError("The openai package is required for cloud readiness summary generation.")

        return OpenAI(api_key=settings.OPENAI_API_KEY)
