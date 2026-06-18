import json
from collections.abc import Callable
from typing import Any

from pydantic import ValidationError

from app.agents.llm_execution import make_trace_logger
from app.agents.pydantic_ai_runtime import build_agent_handle, request_text_output
from app.config import resolve_openai_model, settings
from app.logging.runtime_logger import log_llm_key_usage_end, log_llm_key_usage_start
from app.mcp.tool_registry import ToolRegistry
from app.models.schema import AppCloudReadiness, CloudReadinessSummary, RepoEvaluation, TechEvaluation


SUMMARY_PROMPT = (
    "You are a cloud architect.\n\n"
    "Given structured technology evaluation facts:\n\n"
    "- Identify critical blockers preventing migration\n"
    "- Identify required upgrades\n"
    "- Provide modernization recommendations\n"
    "- Summarize overall readiness clearly\n\n"
    "Rules:\n"
    "- Do NOT repeat information across sections\n"
    "- Separate blockers vs upgrades clearly\n"
    "- Use concise bullet-style outputs\n"
    "- Output MUST be a single JSON object with keys: overall_status, summary, blockers, upgrades_required, modernization_recommendations\n"
    "- Do not include app_name, repos, markdown, or any extra keys\n"
    "- Return output strictly matching the provided schema\n"
    "- Do not include extra text\n"
    "- Only return valid JSON for the defined model"
)


class AppCloudReadinessAgent:
    def __init__(
        self,
        tool_registry: ToolRegistry,
        model: str | None = None,
        client: Any | None = None,
        enable_orchestration: bool = False,
        request_id: str | None = None,
    ) -> None:
        self.tool_registry = tool_registry
        self.model = model or resolve_openai_model("gpt-4.1-mini")
        self.client = client
        self.enable_orchestration = enable_orchestration
        self.request_id = request_id
        self._summary_agent = build_agent_handle(
            model=self.model,
            system_prompt=SUMMARY_PROMPT,
            output_type=str,
        )

    def evaluate_app(self, app_name: str, tech_stack: dict[str, Any], policy: dict[str, Any]) -> dict[str, Any]:
        logger = make_trace_logger("cloud_readiness", self.request_id)
        logger(
            "[agent-mode] compare_mode=policy_json_deterministic "
            "llm_summary=required"
        )
        step_state = {"value": 0}

        def next_step() -> int:
            step_state["value"] += 1
            return step_state["value"]

        repos_input = tech_stack.get("results")
        if not isinstance(repos_input, list):
            logger(
                f"[guardrail] stage=input decision=escalate reason=invalid_tech_stack_payload mode={settings.GUARDRAIL_MODE}"
            )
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
                    logger=logger,
                    step_indexer=next_step,
                )
                status = evaluation.status

                evaluations.append(evaluation)
                all_statuses.append(status)

            repos_output.append(RepoEvaluation(repo_name=repo_name, tech_evaluation=evaluations))

        overall_status = self._aggregate_status(all_statuses)
        if overall_status == "NEEDS_ANALYSIS":
            logger(
                f"[guardrail] stage=policy decision=escalate reason=unknown_technology_detected mode={settings.GUARDRAIL_MODE}"
            )
        summary = self._generate_summary(
            app_name=app_name,
            overall_status=overall_status,
            repos_output=repos_output,
            team=str(tech_stack.get("team") or ""),
        )

        response = AppCloudReadiness(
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
        logger,
        step_indexer: Callable[[], int],
    ) -> TechEvaluation:
        support_status = self._invoke_tool_with_fallback(
            tool_name="check_tech_support",
            logger=logger,
            fallback_value="unknown",
            step_indexer=step_indexer,
            policy=policy,
            tech_name=tech_name,
        )

        if support_status == "unsupported":
            reason = self._invoke_tool_with_fallback(
                tool_name="get_unsupported_reason",
                logger=logger,
                fallback_value="Policy reason unavailable due to tool error",
                step_indexer=step_indexer,
                policy=policy,
                tech_name=tech_name,
            )
            recommendation = self._invoke_tool_with_fallback(
                tool_name="generate_recommendation",
                logger=logger,
                fallback_value=(
                    f"⚠️ Partial Recommendation: {tech_name} is not supported for cloud migration. "
                    "Reason detail unavailable due to tool error."
                ),
                step_indexer=step_indexer,
                evaluation={"status": "unsupported", "tech_name": tech_name, "reason": reason},
            )
            return TechEvaluation(
                tech=tech_name,
                current_version=current_version,
                required_version=None,
                status="UNSUPPORTED",
                recommendation=recommendation,
            )

        if support_status == "unknown":
            recommendation = self._invoke_tool_with_fallback(
                tool_name="generate_recommendation",
                logger=logger,
                fallback_value=(
                    f"⚠️ Partial Recommendation: Unable to classify {tech_name} due to tool error; manual analysis required."
                ),
                step_indexer=step_indexer,
                evaluation={"status": "unknown", "tech_name": tech_name},
            )
            return TechEvaluation(
                tech=tech_name,
                current_version=current_version,
                required_version=None,
                status="UNKNOWN",
                recommendation=recommendation,
            )

        required_version = self._invoke_tool_with_fallback(
            tool_name="get_minimum_version",
            logger=logger,
            fallback_value=None,
            step_indexer=step_indexer,
            policy=policy,
            tech_name=tech_name,
        )
        comparison = self._invoke_tool_with_fallback(
            tool_name="compare_versions",
            logger=logger,
            fallback_value="fail",
            step_indexer=step_indexer,
            current_version=current_version or "",
            required_version=required_version or "",
        )

        if comparison == "pass":
            recommendation = self._invoke_tool_with_fallback(
                tool_name="generate_recommendation",
                logger=logger,
                fallback_value=(
                    f"⚠️ Partial Recommendation: {tech_name} appears cloud-ready, but recommendation tooling is unavailable."
                ),
                step_indexer=step_indexer,
                evaluation={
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

        recommendation = self._invoke_tool_with_fallback(
            tool_name="generate_recommendation",
            logger=logger,
            fallback_value=(
                f"⚠️ Partial Recommendation: Upgrade guidance for {tech_name} is partial because recommendation tooling is unavailable."
            ),
            step_indexer=step_indexer,
            evaluation={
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

    def _invoke_tool_with_fallback(
        self,
        *,
        tool_name: str,
        logger,
        fallback_value: Any,
        step_indexer: Callable[[], int],
        **kwargs: Any,
    ) -> Any:
        step = step_indexer()
        logger(f"[agent-step={step}] action={tool_name}")
        logger(f"[agent-step={step}] input={json.dumps(kwargs, default=str, ensure_ascii=True)}")
        try:
            output = self.tool_registry.invoke(tool_name, **kwargs)
            logger(f"[agent-step={step}] output={json.dumps(output, default=str, ensure_ascii=True)}")
            return output
        except Exception as exc:  # noqa: BLE001
            logger(
                f"[tool-fallback] tool={tool_name} reason=tool_unavailable error={exc} fallback={json.dumps(fallback_value, default=str, ensure_ascii=True)}"
            )
            logger(f"[agent-step={step}] output={json.dumps(fallback_value, default=str, ensure_ascii=True)}")
            return fallback_value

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
        logger = make_trace_logger("cloud_readiness", self.request_id)
        client = self.client
        if client is None:
            if not settings.OPENAI_API_KEY:
                raise RuntimeError("OPENAI_API_KEY is required for cloud readiness summary generation.")
            client = self._create_client()

        blockers: list[str] = []
        upgrades_required: list[str] = []
        modernization_recommendations: list[str] = []

        for repo in repos_output:
            repo_name = repo.repo_name or "unknown-repo"
            for item in repo.tech_evaluation:
                if item.status == "UNSUPPORTED":
                    blockers.append(f"{repo_name}:{item.tech}")
                elif item.status == "UPGRADE_REQUIRED":
                    upgrades_required.append(f"{repo_name}:{item.tech}")
                elif item.status == "UNKNOWN":
                    modernization_recommendations.append(f"Review unknown technology compatibility for {repo_name}:{item.tech}")

        payload = {
            "app_name": app_name,
            "team": team,
            "overall_status": overall_status,
            "facts": {
                "repo_count": len(repos_output),
                "tech_evaluation_count": sum(len(repo.tech_evaluation) for repo in repos_output),
                "blockers": blockers,
                "upgrades_required": upgrades_required,
                "modernization_recommendations": modernization_recommendations,
            },
        }

        last_error: Exception | None = None
        for attempt in range(2):
            try:
                log_llm_key_usage_start(
                    stage="cloud_readiness_summary",
                    model=self.model,
                    configured_model=settings.AI_MODEL,
                )
                try:
                    output_text = request_text_output(
                        model=self.model,
                        system_prompt=SUMMARY_PROMPT,
                        user_prompt=json.dumps(payload, indent=2),
                        client=client,
                        temperature=0,
                        max_output_tokens=1200,
                    )
                finally:
                    log_llm_key_usage_end(stage="cloud_readiness_summary", model=self.model)
                if not output_text:
                    raise RuntimeError("OpenAI returned no structured summary output.")

                normalized_output_text = self._normalize_summary_output_text(output_text)
                summary = CloudReadinessSummary.model_validate_json(normalized_output_text)
                if summary.overall_status != overall_status:
                    summary = summary.model_copy(update={"overall_status": overall_status})
                return summary
            except (ValidationError, RuntimeError) as exc:
                last_error = exc
                logger(f"[agent-step={attempt + 1}] retry={attempt + 1} reason=summary_validation_failed")
                if attempt == 1:
                    break
            except Exception:
                logger("[agent-step=summary] action=error reason=summary_exception")
                raise RuntimeError("Cloud readiness summary generation failed due to LLM exception.")

        logger("[agent-step=summary] action=error reason=summary_validation_failed_after_retry")
        raise RuntimeError(f"Cloud readiness summary generation failed: {last_error}")

    @staticmethod
    def _normalize_summary_output_text(output_text: str) -> str:
        try:
            payload = json.loads(output_text)
        except json.JSONDecodeError:
            return output_text

        if not isinstance(payload, dict):
            return output_text

        normalized_payload = dict(payload)
        normalized_payload["summary"] = AppCloudReadinessAgent._normalize_summary_field(payload.get("summary"))
        for key in ("blockers", "upgrades_required", "modernization_recommendations"):
            normalized_payload[key] = AppCloudReadinessAgent._normalize_list_field(payload.get(key))

        return json.dumps(normalized_payload, ensure_ascii=True)

    @staticmethod
    def _normalize_summary_field(value: Any) -> str:
        if isinstance(value, str):
            normalized = value.strip()
            return normalized or "Summary unavailable."

        if isinstance(value, list):
            parts = [str(item).strip() for item in value if str(item).strip()]
            return " ".join(parts) if parts else "Summary unavailable."

        if value is None:
            return "Summary unavailable."

        normalized = str(value).strip()
        return normalized or "Summary unavailable."

    @staticmethod
    def _normalize_list_field(value: Any) -> list[str]:
        if isinstance(value, list):
            return [str(item).strip() for item in value if str(item).strip()]

        if isinstance(value, str):
            normalized = value.strip()
            return [normalized] if normalized else []

        if value is None:
            return []

        normalized = str(value).strip()
        return [normalized] if normalized else []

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
