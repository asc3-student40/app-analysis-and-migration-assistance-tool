import json
from typing import Any

from pydantic import ValidationError

from app.agents.llm_execution import make_trace_logger
from app.config import settings
from app.mcp.tool_registry import ToolRegistry
from app.models.schema import AppCloudReadinessResponse, CloudReadinessSummary, RepoEvaluation, TechEvaluation


SUMMARY_PROMPT = (
    "You are a cloud architect.\n\n"
    "Given structured technology evaluation results:\n\n"
    "- Identify critical blockers preventing migration\n"
    "- Identify required upgrades\n"
    "- Provide modernization recommendations\n"
    "- Summarize overall readiness clearly\n\n"
    "Rules:\n"
    "- Do NOT repeat information across sections\n"
    "- Separate blockers vs upgrades clearly\n"
    "- Use concise bullet-style outputs\n"
    "- Return strictly structured JSON matching schema"
)


class AppCloudReadinessAgent:
    def __init__(
        self,
        tool_registry: ToolRegistry,
        model: str = "gpt-4.1-mini",
        client: Any | None = None,
        enable_orchestration: bool = False,
        request_id: str | None = None,
    ) -> None:
        self.tool_registry = tool_registry
        self.model = model
        self.client = client
        self.enable_orchestration = enable_orchestration
        self.request_id = request_id

    def evaluate_app(self, app_name: str, tech_stack: dict[str, Any], policy: dict[str, Any]) -> dict[str, Any]:
        logger = make_trace_logger("cloud_readiness", self.request_id)
        logger(
            "[agent-mode] compare_mode=policy_json_deterministic "
            f"llm_summary={'enabled' if bool(settings.OPENAI_API_KEY) else 'disabled'}"
        )

        repos_input = tech_stack.get("results")
        if not isinstance(repos_input, list):
            raise ValueError("Tech stack payload must include a 'results' array")

        repos_output: list[RepoEvaluation] = []
        all_statuses: list[str] = []

        for repo in repos_input:
            if not isinstance(repo, dict):
                continue
            repo_name = str(repo.get("repo_name") or "")
            tech_items = repo.get("tech_stack")
            if not isinstance(tech_items, list):
                tech_items = []

            evaluations: list[TechEvaluation] = []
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

                evaluation = self._evaluate_tech_deterministic(
                    policy=policy,
                    tech_name=normalized_name,
                    current_version=current_version,
                )
                status = evaluation.status

                evaluations.append(evaluation)
                all_statuses.append(status)

            repos_output.append(RepoEvaluation(repo_name=repo_name, tech_evaluation=evaluations))

        overall_status = self._aggregate_status(all_statuses)
        summary = self._generate_summary(
            app_name=app_name,
            overall_status=overall_status,
            repos_output=repos_output,
            team=str(tech_stack.get("team") or ""),
        )

        response = AppCloudReadinessResponse(
            app_name=app_name,
            summary=summary,
            repos=repos_output,
        )

        return response.model_dump()

    def _evaluate_tech_deterministic(
        self,
        *,
        policy: dict[str, Any],
        tech_name: str,
        current_version: str | None,
    ) -> TechEvaluation:
        support_status = self.tool_registry.invoke("check_tech_support", policy, tech_name)

        if support_status == "unsupported":
            reason = self.tool_registry.invoke("get_unsupported_reason", policy, tech_name)
            recommendation = self.tool_registry.invoke(
                "generate_recommendation",
                {"status": "unsupported", "tech_name": tech_name, "reason": reason},
            )
            return TechEvaluation(
                tech=tech_name,
                current_version=current_version,
                required_version=None,
                status="UNSUPPORTED",
                recommendation=recommendation,
            )

        if support_status == "unknown":
            recommendation = self.tool_registry.invoke(
                "generate_recommendation",
                {"status": "unknown", "tech_name": tech_name},
            )
            return TechEvaluation(
                tech=tech_name,
                current_version=current_version,
                required_version=None,
                status="UNKNOWN",
                recommendation=recommendation,
            )

        required_version = self.tool_registry.invoke("get_minimum_version", policy, tech_name)
        comparison = self.tool_registry.invoke("compare_versions", current_version or "", required_version or "")

        if comparison == "pass":
            recommendation = self.tool_registry.invoke(
                "generate_recommendation",
                {
                    "status": "supported-pass",
                    "tech_name": tech_name,
                    "queried_version": current_version or required_version,
                },
            )
            return TechEvaluation(
                tech=tech_name,
                current_version=current_version,
                required_version=required_version,
                status="PASS",
                recommendation=recommendation,
            )

        recommendation = self.tool_registry.invoke(
            "generate_recommendation",
            {
                "status": "supported-upgrade",
                "tech_name": tech_name,
                "required_version": required_version,
            },
        )
        return TechEvaluation(
            tech=tech_name,
            current_version=current_version,
            required_version=required_version,
            status="UPGRADE_REQUIRED",
            recommendation=recommendation,
        )

    @staticmethod
    def _aggregate_status(statuses: list[str]) -> str:
        if any(status == "UNSUPPORTED" for status in statuses):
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
        repos_output: list[RepoEvaluation],
        team: str,
    ) -> CloudReadinessSummary:
        fallback = self._fallback_summary(app_name=app_name, overall_status=overall_status, repos_output=repos_output)

        if not settings.OPENAI_API_KEY:
            return fallback

        client = self.client or self._create_client()
        payload = {
            "app_name": app_name,
            "team": team,
            "overall_status": overall_status,
            "repos": [repo.model_dump() for repo in repos_output],
        }

        last_error: Exception | None = None
        for attempt in range(2):
            try:
                response = client.responses.create(
                    model=self.model,
                    input=[
                        {"role": "system", "content": SUMMARY_PROMPT},
                        {"role": "user", "content": json.dumps(payload, indent=2)},
                    ],
                    temperature=0,
                    max_output_tokens=500,
                )

                output_text = (getattr(response, "output_text", None) or "").strip()
                if not output_text:
                    raise RuntimeError("OpenAI returned no structured summary output.")

                summary = self._parse_summary(output_text)
                if summary.overall_status != overall_status:
                    summary = summary.model_copy(update={"overall_status": overall_status})
                return summary
            except (ValidationError, json.JSONDecodeError, RuntimeError) as exc:
                last_error = exc
                if attempt == 1:
                    break
            except Exception:
                return fallback

        return fallback if last_error is not None else fallback

    @staticmethod
    def _parse_summary(output_text: str) -> CloudReadinessSummary:
        cleaned = output_text.strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.strip("`")
            cleaned = cleaned.replace("json", "", 1).strip()

        payload = json.loads(cleaned)
        return CloudReadinessSummary.model_validate(payload)

    @staticmethod
    def _fallback_summary(
        app_name: str,
        overall_status: str,
        repos_output: list[RepoEvaluation],
    ) -> CloudReadinessSummary:
        blockers: list[str] = []
        upgrades: list[str] = []
        modernization: list[str] = []

        for repo in repos_output:
            repo_name = repo.repo_name or "unknown-repo"
            for item in repo.tech_evaluation:
                tech = item.tech
                status = item.status
                if status == "UNSUPPORTED":
                    blockers.append(f"{repo_name}:{tech}")
                elif status == "UPGRADE_REQUIRED":
                    upgrades.append(f"{repo_name}:{tech}")
                elif status == "UNKNOWN":
                    modernization.append(f"Review unknown technology compatibility for {repo_name}:{tech}")

        summary_parts = [f"App '{app_name}' overall status is {overall_status}."]
        if blockers:
            summary_parts.append(f"Critical blockers: {len(blockers)} unsupported technologies.")
        if upgrades:
            summary_parts.append(f"Required upgrades: {len(upgrades)} technologies below policy minimum.")
        if modernization:
            summary_parts.append(f"Modernization analysis needed for {len(modernization)} unknown technologies.")

        return CloudReadinessSummary(
            overall_status=overall_status,
            summary=" ".join(summary_parts),
            blockers=blockers,
            upgrades_required=upgrades,
            modernization_recommendations=modernization,
        )

    def _create_client(self) -> Any:
        try:
            from openai import OpenAI
        except ImportError:
            raise RuntimeError("The openai package is required for cloud readiness summary generation.")

        return OpenAI(api_key=settings.OPENAI_API_KEY)
