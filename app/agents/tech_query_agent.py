import json
import re
from collections.abc import Callable
from typing import Any

from pydantic import ValidationError

from app.agents.llm_execution import LLMToolExecutionLoop, make_trace_logger
from app.config import resolve_openai_model, settings
from app.logging.runtime_logger import log_llm_key_usage_end, log_llm_key_usage_start
from app.mcp.tool_registry import ToolRegistry
from app.models.schema import TechQueryInput, TechQueryParseResult, TechQueryResponse


PARSE_PROMPT = (
    "Classify the user query into one intent and extract entities. "
    "Return output strictly matching the provided schema. "
    "Do not include extra text. "
    "Only return valid JSON for the defined model with fields: intent, tech_name, version. "
    "Allowed intent values: tech_version_check, tech_only_check, list_supported, list_unsupported. "
    "If a field is unavailable set it to null."
)

ORCHESTRATION_PROMPT = (
    "You are an AI agent with access to tools. "
    "At each step: analyze state, choose one tool action, provide input, and stop with final_answer when done. "
    "Return output strictly matching the provided schema. "
    "Do not include extra text. "
    "Only return valid JSON for the defined model with thought, action, input."
)


class TechQueryAgent:
    def __init__(
        self,
        tool_registry: ToolRegistry,
        model: str | None = None,
        client: Any | None = None,
        enable_llm_parse: bool = False,
        request_id: str | None = None,
    ) -> None:
        self.tool_registry = tool_registry
        self.model = model or resolve_openai_model("gpt-4.1-mini")
        self.client = client
        self.enable_llm_parse = enable_llm_parse
        self.request_id = request_id

    def classify_intent(self, user_query: str) -> str:
        text = user_query.strip().lower()

        if re.search(r"\blist\b", text) and re.search(r"\bunsupported\b", text):
            return "list_unsupported"
        if re.search(r"\blist\b", text) and re.search(r"\bsupported\b", text):
            return "list_supported"

        _, maybe_version = self.parse_query(user_query)
        if maybe_version:
            return "tech_version_check"

        return "tech_only_check"

    def parse_query(self, user_query: str) -> tuple[str, str | None]:
        query = user_query.strip()
        if not query:
            return "", None

        lowered = query.lower()
        for prefix in ("is ", "check ", "validate ", "evaluate "):
            if lowered.startswith(prefix):
                query = query[len(prefix) :].strip()
                lowered = query.lower()

        query = re.sub(r"\?$", "", query).strip()

        match = re.search(r"\b(\d+(?:\.\d+){0,2})\b", query)
        if match:
            version = match.group(1)
            tech_name = (query[: match.start()] + query[match.end() :]).strip(" -,:;")
            if not tech_name:
                tech_name = query.strip()
            return tech_name, version

        return query, None

    def run(self, user_query: str, policy: dict[str, Any]) -> str:
        logger = make_trace_logger("tech_query", self.request_id)
        try:
            validated_input = TechQueryInput.model_validate({"query": user_query})
        except ValidationError as exc:
            logger(
                f"[guardrail] stage=input decision=escalate reason=invalid_query mode={settings.GUARDRAIL_MODE} error={exc}"
            )
            raise ValueError("Query is required") from exc

        multi_tech_names = self._extract_multi_tech_candidates(user_query=user_query, policy=policy)
        if multi_tech_names:
            logger(
                f"[guardrail] stage=policy decision=allow reason=multi_tech_policy_match mode={settings.GUARDRAIL_MODE}"
            )
            logger("[agent-mode] mode=deterministic reason=multi_tech_comparison_query")
            response = self._run_multi_tech_comparison(policy=policy, tech_names=multi_tech_names, logger=logger)
            return self._validate_output_schema(response)

        if self.enable_llm_parse and settings.OPENAI_API_KEY:
            logger("[agent-mode] mode=llm_orchestrated")
            response = self._run_with_orchestration(user_query=validated_input.query, policy=policy, logger=logger)
            return self._validate_output_schema(response)
        logger("[agent-mode] mode=deterministic reason=llm_parse_disabled_or_missing_key")
        response = self._run_deterministic(user_query=validated_input.query, policy=policy, logger=logger)
        return self._validate_output_schema(response)

    @staticmethod
    def _validate_output_schema(response: str) -> str:
        return TechQueryResponse.model_validate({"response": response}).response

    def _run_multi_tech_comparison(
        self,
        *,
        policy: dict[str, Any],
        tech_names: list[str],
        logger: Callable[[str], None],
    ) -> str:
        support_by_tech: dict[str, str] = {}
        for tech_name in tech_names:
            support_by_tech[tech_name] = self._invoke_tool_with_reason(
                "check_tech_support",
                "I need to classify whether this technology is supported by policy.",
                logger,
                policy,
                tech_name,
            )

        supported = [name for name, status in support_by_tech.items() if status == "supported"]
        unsupported = [name for name, status in support_by_tech.items() if status == "unsupported"]
        unknown = [name for name, status in support_by_tech.items() if status == "unknown"]

        if len(supported) == 1 and len(unsupported) >= 1:
            chosen = supported[0]
            rejected = unsupported[0]
            return f"For cloud-readiness, use {chosen}. {chosen} is supported; {rejected} is unsupported."

        if len(supported) >= 2 and not unsupported and not unknown:
            choices = ", ".join(supported)
            return f"Both options are cloud-ready: {choices}."

        if len(unsupported) >= 1 and not supported and not unknown:
            reasons: list[str] = []
            for tech_name in unsupported:
                reason = self._invoke_tool_with_reason(
                    "get_unsupported_reason",
                    "I need the policy rationale before returning an unsupported verdict.",
                    logger,
                    policy,
                    tech_name,
                )
                if isinstance(reason, str) and reason.strip():
                    reasons.append(f"{tech_name}: {reason}")
            details = f" Reasons: {'; '.join(reasons)}" if reasons else ""
            joined = ", ".join(unsupported)
            return f"Neither option is cloud-ready: {joined}.{details}"

        parts: list[str] = []
        if supported:
            parts.append(f"Supported: {', '.join(supported)}")
        if unsupported:
            parts.append(f"Unsupported: {', '.join(unsupported)}")
        if unknown:
            logger(
                f"[guardrail] stage=policy decision=escalate reason=unknown_technology mode={settings.GUARDRAIL_MODE} details={','.join(unknown)}"
            )
            parts.append(f"Unknown: {', '.join(unknown)}")
        return " | ".join(parts) if parts else "❓ Unknown: Technology not present in policy. Requires human analysis"

    def _run_deterministic(
        self,
        user_query: str,
        policy: dict[str, Any],
        logger: Callable[[str], None],
    ) -> str:
        query = user_query.strip()
        if not query:
            raise ValueError("Query is required")

        intent, tech_name, queried_version = self._resolve_query(query, policy)

        if intent == "list_supported":
            rows = self._invoke_tool_with_reason(
                "list_supported_technologies",
                "I need the full supported technology list to answer this request.",
                logger,
                policy,
            )
            if not rows:
                return "❓ Unknown: No supported technologies found in policy"
            return self._format_supported_rows(rows)

        if intent == "list_unsupported":
            rows = self._invoke_tool_with_reason(
                "list_unsupported_technologies",
                "I need the full unsupported technology list to answer this request.",
                logger,
                policy,
            )
            if not rows:
                return "❓ Unknown: No unsupported technologies found in policy"
            return self._format_unsupported_rows(rows)

        if not tech_name:
            logger(
                f"[guardrail] stage=policy decision=escalate reason=no_policy_mapped_technology mode={settings.GUARDRAIL_MODE}"
            )
            return "❓ Unknown: Technology not present in policy. Requires human analysis"

        support_status = self._invoke_tool_with_reason(
            "check_tech_support",
            "I need to classify whether this technology is supported by policy.",
            logger,
            policy,
            tech_name,
        )

        if support_status == "unknown":
            logger(
                f"[guardrail] stage=policy decision=escalate reason=unknown_technology mode={settings.GUARDRAIL_MODE} tech={tech_name}"
            )
            return self._invoke_tool_with_reason(
                "generate_recommendation",
                "I need a user-facing recommendation for an unknown technology.",
                logger,
                {"status": "unknown", "tech_name": tech_name},
            )

        if support_status == "unsupported":
            reason = self._invoke_tool_with_reason(
                "get_unsupported_reason",
                "I need the policy rationale before returning an unsupported verdict.",
                logger,
                policy,
                tech_name,
            )
            return self._invoke_tool_with_reason(
                "generate_recommendation",
                "I need a user-facing recommendation that includes the unsupported reason.",
                logger,
                {"status": "unsupported", "tech_name": tech_name, "reason": reason},
            )

        required_version = self._invoke_tool_with_reason(
            "get_minimum_version",
            "I need the minimum required version to evaluate cloud readiness.",
            logger,
            policy,
            tech_name,
        )

        if intent == "tech_version_check" and queried_version and required_version:
            comparison = self._invoke_tool_with_reason(
                "compare_versions",
                "I need to compare the provided version against the policy minimum.",
                logger,
                queried_version,
                required_version,
            )
            status = "supported-pass" if comparison == "pass" else "supported-upgrade"
            return self._invoke_tool_with_reason(
                "generate_recommendation",
                "I need a user-facing recommendation based on the version comparison result.",
                logger,
                {
                    "status": status,
                    "tech_name": tech_name,
                    "queried_version": queried_version,
                    "required_version": required_version,
                },
            )

        return self._invoke_tool_with_reason(
            "generate_recommendation",
            "I need a user-facing recommendation for a supported technology without a provided version.",
            logger,
            {"status": "supported-no-version", "tech_name": tech_name, "required_version": required_version},
        )

    def _run_with_orchestration(
        self,
        user_query: str,
        policy: dict[str, Any],
        logger: Callable[[str], None],
    ) -> str:
        query = user_query.strip()
        if not query:
            raise ValueError("Query is required")

        intent, tech_name, queried_version = self._resolve_query(query, policy)
        client = self.client
        if client is None:
            try:
                from openai import OpenAI
            except ImportError:
                return self._run_deterministic(user_query=user_query, policy=policy, logger=logger)
            client = OpenAI(api_key=settings.OPENAI_API_KEY)

        available_tools = [
            "check_tech_support",
            "get_minimum_version",
            "compare_versions",
            "generate_recommendation",
            "list_supported_technologies",
            "list_unsupported_technologies",
            "get_unsupported_reason",
        ]
        loop = LLMToolExecutionLoop(
            model=self.model,
            client=client,
            system_prompt=ORCHESTRATION_PROMPT,
            available_tools=available_tools,
            max_steps=6,
            logger=logger,
        )

        state: dict[str, Any] = {
            "policy": policy,
            "intent": intent,
            "tech_name": tech_name,
            "queried_version": queried_version,
            "support_status": None,
            "required_version": None,
            "comparison": None,
            "reason": None,
            "recommendation": None,
            "supported_rows": None,
            "unsupported_rows": None,
            "history": [],
        }

        def dispatch_tool(action: str, action_input: dict[str, Any], current_state: dict[str, Any]) -> Any:
            return self._dispatch_orchestration_tool(
                action=action,
                action_input=action_input,
                current_state=current_state,
                logger=logger,
            )

        def validate_tool_input(action: str, action_input: dict[str, Any], current_state: dict[str, Any]) -> tuple[bool, str | None]:
            return self._validate_orchestration_tool_input(
                action=action,
                action_input=action_input,
                current_state=current_state,
            )

        def finalize(current_state: dict[str, Any]) -> str:
            return TechQueryResponse(response=self._finalize_response(current_state, logger)).response

        def fallback(current_state: dict[str, Any]) -> str:
            logger("[agent-mode] mode=deterministic_fallback reason=max_steps_or_nonconverged")
            return self._run_deterministic(user_query=user_query, policy=current_state["policy"], logger=logger)

        def user_prompt_builder(current_state: dict[str, Any], available: list[str]) -> str:
            return json.dumps(
                {
                    "goal": "Answer the cloud-readiness tech query.",
                    "available_tools": available,
                    "state": {
                        "intent": current_state["intent"],
                        "tech_name": current_state["tech_name"],
                        "queried_version": current_state["queried_version"],
                        "support_status": current_state.get("support_status"),
                        "required_version": current_state.get("required_version"),
                        "comparison": current_state.get("comparison"),
                        "has_recommendation": isinstance(current_state.get("recommendation"), str),
                        "history": current_state.get("history", []),
                    },
                    "completion_rule": "Use final_answer only when enough state exists to produce the exact response.",
                },
                ensure_ascii=True,
            )

        try:
            return loop.run(
                state=state,
                dispatch_tool=dispatch_tool,
                finalize=finalize,
                fallback=fallback,
                user_prompt_builder=user_prompt_builder,
                validate_tool_input=validate_tool_input,
            )
        except Exception:
            logger("[agent-mode] mode=deterministic_fallback reason=orchestration_exception")
            return self._run_deterministic(user_query=user_query, policy=policy, logger=logger)

    @staticmethod
    def _log_tool_selection(logger: Callable[[str], None], tool_name: str, reason: str) -> None:
        logger(f"[tool-selection] tool={tool_name} reason={reason}")

    def _dispatch_orchestration_tool(
        self,
        *,
        action: str,
        action_input: dict[str, Any],
        current_state: dict[str, Any],
        logger: Callable[[str], None],
    ) -> Any:
        policy_obj = current_state["policy"]
        tech = str(action_input.get("tech_name") or current_state.get("tech_name") or "")
        if action == "check_tech_support":
            result = self._invoke_tool_with_reason(
                "check_tech_support",
                "I need to classify whether this technology is supported by policy.",
                logger,
                policy_obj,
                tech,
            )
            current_state["support_status"] = result
            return {"support_status": result}
        if action == "get_minimum_version":
            result = self._invoke_tool_with_reason(
                "get_minimum_version",
                "I need the minimum required version to evaluate cloud readiness.",
                logger,
                policy_obj,
                tech,
            )
            current_state["required_version"] = result
            return {"required_version": result}
        if action == "compare_versions":
            current = str(action_input.get("queried_version") or current_state.get("queried_version") or "")
            required = str(action_input.get("required_version") or current_state.get("required_version") or "")
            result = self._invoke_tool_with_reason(
                "compare_versions",
                "I need to compare the provided version against the policy minimum.",
                logger,
                current,
                required,
            )
            current_state["comparison"] = result
            return {"comparison": result}
        if action == "get_unsupported_reason":
            result = self._invoke_tool_with_reason(
                "get_unsupported_reason",
                "I need the policy rationale before returning an unsupported verdict.",
                logger,
                policy_obj,
                tech,
            )
            current_state["reason"] = result
            return {"reason": result}
        if action == "generate_recommendation":
            payload = action_input.get("evaluation")
            if not isinstance(payload, dict):
                payload = self._build_recommendation_payload(current_state)
            result = self._invoke_tool_with_reason(
                "generate_recommendation",
                "I need a final user-facing recommendation based on current evaluation state.",
                logger,
                payload,
            )
            current_state["recommendation"] = result
            return {"recommendation": result}
        if action == "list_supported_technologies":
            rows = self._invoke_tool_with_reason(
                "list_supported_technologies",
                "I need the full supported technology list to answer this request.",
                logger,
                policy_obj,
            )
            current_state["supported_rows"] = rows
            return {"count": len(rows) if isinstance(rows, list) else 0}
        if action == "list_unsupported_technologies":
            rows = self._invoke_tool_with_reason(
                "list_unsupported_technologies",
                "I need the full unsupported technology list to answer this request.",
                logger,
                policy_obj,
            )
            current_state["unsupported_rows"] = rows
            return {"count": len(rows) if isinstance(rows, list) else 0}
        return {"error": f"unsupported action '{action}'"}

    def _validate_orchestration_tool_input(
        self,
        *,
        action: str,
        action_input: dict[str, Any],
        current_state: dict[str, Any],
    ) -> tuple[bool, str | None]:
        if action in {"check_tech_support", "get_minimum_version", "get_unsupported_reason"}:
            tech = str(action_input.get("tech_name") or current_state.get("tech_name") or "").strip()
            return (bool(tech), "tech_name is required")

        if action == "compare_versions":
            current = str(action_input.get("queried_version") or current_state.get("queried_version") or "").strip()
            required = str(action_input.get("required_version") or current_state.get("required_version") or "").strip()
            return (bool(current and required), "queried_version and required_version are required")

        if action == "generate_recommendation":
            payload = action_input.get("evaluation")
            if payload is None:
                payload = self._build_recommendation_payload(current_state)
            if not isinstance(payload, dict) or not payload.get("status"):
                return False, "generate_recommendation requires an evaluation payload with status"
            return True, None

        if action in {"list_supported_technologies", "list_unsupported_technologies"}:
            return True, None

        return False, f"unsupported action '{action}'"

    def _invoke_tool_with_reason(
        self,
        tool_name: str,
        reason: str,
        logger: Callable[[str], None],
        *args: Any,
    ) -> Any:
        self._log_tool_selection(logger, tool_name, reason)
        try:
            return self.tool_registry.invoke(tool_name, *args)
        except Exception as exc:  # noqa: BLE001
            fallback = self._fallback_tool_result(tool_name=tool_name, args=args)
            logger(
                f"[tool-fallback] tool={tool_name} reason=tool_unavailable error={exc} fallback={json.dumps(fallback, default=str, ensure_ascii=True)}"
            )
            return fallback

    @staticmethod
    def _fallback_tool_result(tool_name: str, args: tuple[Any, ...]) -> Any:
        if tool_name == "check_tech_support":
            return "unknown"
        if tool_name == "get_minimum_version":
            return None
        if tool_name == "compare_versions":
            return "fail"
        if tool_name == "get_unsupported_reason":
            return "Policy reason unavailable due to tool error"
        if tool_name == "list_supported_technologies":
            return []
        if tool_name == "list_unsupported_technologies":
            return []
        if tool_name == "generate_recommendation":
            evaluation = args[0] if args else {}
            tech_name = "Technology"
            if isinstance(evaluation, dict):
                tech_name = str(evaluation.get("tech_name") or tech_name)
            return (
                f"⚠️ Partial Recommendation: Unable to complete full policy evaluation for {tech_name}. "
                "Please retry or perform manual validation."
            )
        return {
            "error": "tool_unavailable",
            "tool": tool_name,
        }

    def _build_recommendation_payload(self, state: dict[str, Any]) -> dict[str, Any]:
        support_status = state.get("support_status")
        tech_name = state.get("tech_name")

        if support_status == "unknown":
            return {"status": "unknown", "tech_name": tech_name}
        if support_status == "unsupported":
            return {"status": "unsupported", "tech_name": tech_name, "reason": state.get("reason")}
        if state.get("intent") == "tech_version_check" and state.get("comparison") == "pass":
            return {
                "status": "supported-pass",
                "tech_name": tech_name,
                "queried_version": state.get("queried_version") or state.get("required_version"),
                "required_version": state.get("required_version"),
            }
        if state.get("intent") == "tech_version_check":
            return {
                "status": "supported-upgrade",
                "tech_name": tech_name,
                "queried_version": state.get("queried_version"),
                "required_version": state.get("required_version"),
            }
        return {
            "status": "supported-no-version",
            "tech_name": tech_name,
            "required_version": state.get("required_version"),
        }

    @staticmethod
    def _format_supported_rows(rows: list[dict[str, Any]]) -> str:
        lines = ["✅ Supported technologies:"]
        for row in rows:
            name = row.get("name", "Unknown")
            minimum = row.get("min_version")
            suffix = f" (min {minimum}+)" if minimum else ""
            lines.append(f"- {name}{suffix}")
        return "\n".join(lines)

    @staticmethod
    def _format_unsupported_rows(rows: list[dict[str, Any]]) -> str:
        lines = ["❌ Not Supported technologies:"]
        for row in rows:
            name = row.get("name", "Unknown")
            reason = row.get("reason")
            suffix = f": {reason}" if reason else ""
            lines.append(f"- {name}{suffix}")
        return "\n".join(lines)

    def _finalize_list_supported(self, state: dict[str, Any], logger: Callable[[str], None]) -> str:
        rows = state.get("supported_rows")
        if not isinstance(rows, list):
            rows = self._invoke_tool_with_reason(
                "list_supported_technologies",
                "I need the full supported technology list to finalize the response.",
                logger,
                state["policy"],
            )
        if not rows:
            return "❓ Unknown: No supported technologies found in policy"
        return self._format_supported_rows(rows)

    def _finalize_list_unsupported(self, state: dict[str, Any], logger: Callable[[str], None]) -> str:
        rows = state.get("unsupported_rows")
        if not isinstance(rows, list):
            rows = self._invoke_tool_with_reason(
                "list_unsupported_technologies",
                "I need the full unsupported technology list to finalize the response.",
                logger,
                state["policy"],
            )
        if not rows:
            return "❓ Unknown: No unsupported technologies found in policy"
        return self._format_unsupported_rows(rows)

    def _finalize_response(self, state: dict[str, Any], logger: Callable[[str], None]) -> str:
        final_answer_input = state.get("final_answer_input")
        if isinstance(final_answer_input, dict):
            answer_text = final_answer_input.get("answer")
            if isinstance(answer_text, str) and answer_text.strip():
                return answer_text.strip()

        intent = state.get("intent")
        if intent == "list_supported":
            return self._finalize_list_supported(state, logger)

        if intent == "list_unsupported":
            return self._finalize_list_unsupported(state, logger)

        tech_name = state.get("tech_name")
        if not tech_name:
            logger(
                f"[guardrail] stage=policy decision=escalate reason=no_policy_mapped_technology mode={settings.GUARDRAIL_MODE}"
            )
            return "❓ Unknown: Technology not present in policy. Requires human analysis"

        recommendation = state.get("recommendation")
        if isinstance(recommendation, str) and recommendation:
            return recommendation

        support_status = state.get("support_status")
        if support_status is None:
            support_status = self._invoke_tool_with_reason(
                "check_tech_support",
                "I need to classify whether this technology is supported by policy.",
                logger,
                state["policy"],
                tech_name,
            )
            state["support_status"] = support_status

        if support_status == "unknown":
            logger(
                f"[guardrail] stage=policy decision=escalate reason=unknown_technology mode={settings.GUARDRAIL_MODE} tech={tech_name}"
            )
            return self._invoke_tool_with_reason(
                "generate_recommendation",
                "I need a user-facing recommendation for an unknown technology.",
                logger,
                {"status": "unknown", "tech_name": tech_name},
            )
        if support_status == "unsupported":
            reason = state.get("reason")
            if not reason:
                reason = self._invoke_tool_with_reason(
                    "get_unsupported_reason",
                    "I need the policy rationale before returning an unsupported verdict.",
                    logger,
                    state["policy"],
                    tech_name,
                )
            return self._invoke_tool_with_reason(
                "generate_recommendation",
                "I need a user-facing recommendation that includes the unsupported reason.",
                logger,
                {"status": "unsupported", "tech_name": tech_name, "reason": reason},
            )

        required_version = state.get("required_version")
        if not required_version:
            required_version = self._invoke_tool_with_reason(
                "get_minimum_version",
                "I need the minimum required version to evaluate cloud readiness.",
                logger,
                state["policy"],
                tech_name,
            )
            state["required_version"] = required_version

        if state.get("intent") == "tech_version_check" and state.get("queried_version") and required_version:
            comparison = state.get("comparison")
            if not comparison:
                comparison = self._invoke_tool_with_reason(
                    "compare_versions",
                    "I need to compare the provided version against the policy minimum.",
                    logger,
                    state.get("queried_version"),
                    required_version,
                )
            status = "supported-pass" if comparison == "pass" else "supported-upgrade"
            return self._invoke_tool_with_reason(
                "generate_recommendation",
                "I need a user-facing recommendation based on the version comparison result.",
                logger,
                {
                    "status": status,
                    "tech_name": tech_name,
                    "queried_version": state.get("queried_version"),
                    "required_version": required_version,
                },
            )

        return self._invoke_tool_with_reason(
            "generate_recommendation",
            "I need a user-facing recommendation for a supported technology without a provided version.",
            logger,
            {"status": "supported-no-version", "tech_name": tech_name, "required_version": required_version},
        )

    def _resolve_query(self, user_query: str, policy: dict[str, Any]) -> tuple[str, str, str | None]:
        # Deterministic baseline parser remains the fallback source of truth.
        fallback_intent = self.classify_intent(user_query)
        fallback_tech_name, fallback_version = self.parse_query(user_query)

        if not self.enable_llm_parse:
            return fallback_intent, fallback_tech_name, fallback_version

        # Avoid unnecessary model calls for clear deterministic list intents.
        if fallback_intent in {"list_supported", "list_unsupported"}:
            return fallback_intent, "", None

        llm_result = self._parse_query_with_llm(user_query)
        if llm_result is None:
            return fallback_intent, fallback_tech_name, fallback_version

        resolved_intent = llm_result.intent or fallback_intent
        resolved_tech = self._canonicalize_name(policy=policy, tech_name=(llm_result.tech_name or fallback_tech_name).strip())
        resolved_version = llm_result.version or fallback_version
        return resolved_intent, resolved_tech, resolved_version

    @staticmethod
    def _extract_multi_tech_candidates(user_query: str, policy: dict[str, Any]) -> list[str]:
        query = (user_query or "").strip()
        if not query:
            return []

        lowered = query.lower()
        if " or " not in lowered and " vs " not in lowered:
            return []

        candidates: list[str] = []
        for source_key in ("supported_tech", "unsupported_tech"):
            entries = policy.get(source_key, {}) if isinstance(policy, dict) else {}
            if not isinstance(entries, dict):
                continue
            for tech_name in entries.keys():
                if not isinstance(tech_name, str) or not tech_name.strip():
                    continue
                pattern = rf"\b{re.escape(tech_name.strip().lower())}\b"
                if re.search(pattern, lowered) and tech_name not in candidates:
                    candidates.append(tech_name)

        return candidates if len(candidates) >= 2 else []

    @staticmethod
    def _canonicalize_name(policy: dict[str, Any] | None, tech_name: str) -> str:
        if not tech_name:
            return tech_name
        if not isinstance(policy, dict):
            return tech_name

        supported = policy.get("supported_tech", {})
        if isinstance(supported, dict):
            for key in supported.keys():
                if isinstance(key, str) and key.strip().lower() == tech_name.strip().lower():
                    return key

        unsupported = policy.get("unsupported_tech", {})
        if isinstance(unsupported, dict):
            for key in unsupported.keys():
                if isinstance(key, str) and key.strip().lower() == tech_name.strip().lower():
                    return key

        return tech_name

    def _parse_query_with_llm(self, user_query: str) -> TechQueryParseResult | None:
        if not settings.OPENAI_API_KEY:
            return None

        client = self.client
        if client is None:
            try:
                from openai import OpenAI
            except ImportError:
                return None
            client = OpenAI(api_key=settings.OPENAI_API_KEY)

        for _ in range(2):
            try:
                log_llm_key_usage_start(
                    stage="tech_query_parse",
                    model=self.model,
                    configured_model=settings.AI_MODEL,
                )
                try:
                    response = client.responses.create(
                        model=self.model,
                        input=[
                            {"role": "system", "content": PARSE_PROMPT},
                            {"role": "user", "content": user_query},
                        ],
                        temperature=0,
                        max_output_tokens=200,
                    )
                finally:
                    log_llm_key_usage_end(stage="tech_query_parse", model=self.model)
                text = (getattr(response, "output_text", None) or "").strip()
                if not text:
                    continue
                return self._parse_llm_result(text)
            except ValidationError:
                continue
            except Exception:
                return None

        return None

    @staticmethod
    def _parse_llm_result(output_text: str) -> TechQueryParseResult:
        return TechQueryParseResult.model_validate_json(output_text)
