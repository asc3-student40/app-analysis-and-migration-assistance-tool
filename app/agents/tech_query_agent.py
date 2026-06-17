import json
import re
from typing import Any

from pydantic import ValidationError

from app.agents.llm_execution import LLMToolExecutionLoop, make_trace_logger
from app.config import settings
from app.mcp.tool_registry import ToolRegistry
from app.models.schema import TechQueryParseResult


PARSE_PROMPT = (
    "Classify the user query into one intent and extract entities. "
    "Return ONLY JSON with fields: intent, tech_name, version. "
    "Allowed intent values: tech_version_check, tech_only_check, list_supported, list_unsupported. "
    "If a field is unavailable set it to null."
)

ORCHESTRATION_PROMPT = (
    "You are an AI agent with access to tools. "
    "At each step: analyze state, choose one tool action, provide input, and stop with final_answer when done. "
    "Return only JSON with thought, action, input."
)


class TechQueryAgent:
    def __init__(
        self,
        tool_registry: ToolRegistry,
        model: str = "gpt-4.1-mini",
        client: Any | None = None,
        enable_llm_parse: bool = False,
        request_id: str | None = None,
    ) -> None:
        self.tool_registry = tool_registry
        self.model = model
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
        if self.enable_llm_parse and settings.OPENAI_API_KEY:
            logger("[agent-mode] mode=llm_orchestrated")
            return self._run_with_orchestration(user_query=user_query, policy=policy)
        logger("[agent-mode] mode=deterministic reason=llm_parse_disabled_or_missing_key")
        return self._run_deterministic(user_query=user_query, policy=policy)

    def _run_deterministic(self, user_query: str, policy: dict[str, Any]) -> str:
        query = user_query.strip()
        if not query:
            raise ValueError("Query is required")

        intent, tech_name, queried_version = self._resolve_query(query, policy)

        if intent == "list_supported":
            rows = self.tool_registry.invoke("list_supported_technologies", policy)
            if not rows:
                return "❓ Unknown: No supported technologies found in policy"
            lines = ["✅ Supported technologies:"]
            for row in rows:
                name = row.get("name", "Unknown")
                minimum = row.get("min_version")
                suffix = f" (min {minimum}+)" if minimum else ""
                lines.append(f"- {name}{suffix}")
            return "\n".join(lines)

        if intent == "list_unsupported":
            rows = self.tool_registry.invoke("list_unsupported_technologies", policy)
            if not rows:
                return "❓ Unknown: No unsupported technologies found in policy"
            lines = ["❌ Not Supported technologies:"]
            for row in rows:
                name = row.get("name", "Unknown")
                reason = row.get("reason")
                suffix = f": {reason}" if reason else ""
                lines.append(f"- {name}{suffix}")
            return "\n".join(lines)

        if not tech_name:
            return "❓ Unknown: Technology not present in policy. Requires human analysis"

        support_status = self.tool_registry.invoke("check_tech_support", policy, tech_name)

        if support_status == "unknown":
            return self.tool_registry.invoke("generate_recommendation", {"status": "unknown", "tech_name": tech_name})

        if support_status == "unsupported":
            reason = self.tool_registry.invoke("get_unsupported_reason", policy, tech_name)
            return self.tool_registry.invoke(
                "generate_recommendation",
                {"status": "unsupported", "tech_name": tech_name, "reason": reason},
            )

        required_version = self.tool_registry.invoke("get_minimum_version", policy, tech_name)

        if intent == "tech_version_check" and queried_version and required_version:
            comparison = self.tool_registry.invoke("compare_versions", queried_version, required_version)
            status = "supported-pass" if comparison == "pass" else "supported-upgrade"
            return self.tool_registry.invoke(
                "generate_recommendation",
                {
                    "status": status,
                    "tech_name": tech_name,
                    "queried_version": queried_version,
                    "required_version": required_version,
                },
            )

        return self.tool_registry.invoke(
            "generate_recommendation",
            {"status": "supported-no-version", "tech_name": tech_name, "required_version": required_version},
        )

    def _run_with_orchestration(self, user_query: str, policy: dict[str, Any]) -> str:
        query = user_query.strip()
        if not query:
            raise ValueError("Query is required")

        intent, tech_name, queried_version = self._resolve_query(query, policy)
        client = self.client
        if client is None:
            try:
                from openai import OpenAI
            except ImportError:
                return self._run_deterministic(user_query, policy)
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
            logger=make_trace_logger("tech_query", self.request_id),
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
            policy_obj = current_state["policy"]
            tech = str(action_input.get("tech_name") or current_state.get("tech_name") or "")
            if action == "check_tech_support":
                result = self.tool_registry.invoke("check_tech_support", policy_obj, tech)
                current_state["support_status"] = result
                return {"support_status": result}
            if action == "get_minimum_version":
                result = self.tool_registry.invoke("get_minimum_version", policy_obj, tech)
                current_state["required_version"] = result
                return {"required_version": result}
            if action == "compare_versions":
                current = str(action_input.get("queried_version") or current_state.get("queried_version") or "")
                required = str(action_input.get("required_version") or current_state.get("required_version") or "")
                result = self.tool_registry.invoke("compare_versions", current, required)
                current_state["comparison"] = result
                return {"comparison": result}
            if action == "get_unsupported_reason":
                result = self.tool_registry.invoke("get_unsupported_reason", policy_obj, tech)
                current_state["reason"] = result
                return {"reason": result}
            if action == "generate_recommendation":
                payload = action_input.get("evaluation")
                if not isinstance(payload, dict):
                    payload = self._build_recommendation_payload(current_state)
                result = self.tool_registry.invoke("generate_recommendation", payload)
                current_state["recommendation"] = result
                return {"recommendation": result}
            if action == "list_supported_technologies":
                rows = self.tool_registry.invoke("list_supported_technologies", policy_obj)
                current_state["supported_rows"] = rows
                return {"count": len(rows) if isinstance(rows, list) else 0}
            if action == "list_unsupported_technologies":
                rows = self.tool_registry.invoke("list_unsupported_technologies", policy_obj)
                current_state["unsupported_rows"] = rows
                return {"count": len(rows) if isinstance(rows, list) else 0}
            return {"error": f"unsupported action '{action}'"}

        def finalize(current_state: dict[str, Any]) -> str:
            return self._finalize_response(current_state)

        def fallback(current_state: dict[str, Any]) -> str:
            logger = make_trace_logger("tech_query", self.request_id)
            logger("[agent-mode] mode=deterministic_fallback reason=max_steps_or_nonconverged")
            return self._run_deterministic(user_query=user_query, policy=current_state["policy"])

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
            )
        except Exception:
            logger = make_trace_logger("tech_query", self.request_id)
            logger("[agent-mode] mode=deterministic_fallback reason=orchestration_exception")
            return self._run_deterministic(user_query=user_query, policy=policy)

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

    def _finalize_response(self, state: dict[str, Any]) -> str:
        intent = state.get("intent")
        if intent == "list_supported":
            rows = state.get("supported_rows")
            if not isinstance(rows, list):
                rows = self.tool_registry.invoke("list_supported_technologies", state["policy"])
            if not rows:
                return "❓ Unknown: No supported technologies found in policy"
            lines = ["✅ Supported technologies:"]
            for row in rows:
                name = row.get("name", "Unknown")
                minimum = row.get("min_version")
                suffix = f" (min {minimum}+)" if minimum else ""
                lines.append(f"- {name}{suffix}")
            return "\n".join(lines)

        if intent == "list_unsupported":
            rows = state.get("unsupported_rows")
            if not isinstance(rows, list):
                rows = self.tool_registry.invoke("list_unsupported_technologies", state["policy"])
            if not rows:
                return "❓ Unknown: No unsupported technologies found in policy"
            lines = ["❌ Not Supported technologies:"]
            for row in rows:
                name = row.get("name", "Unknown")
                reason = row.get("reason")
                suffix = f": {reason}" if reason else ""
                lines.append(f"- {name}{suffix}")
            return "\n".join(lines)

        tech_name = state.get("tech_name")
        if not tech_name:
            return "❓ Unknown: Technology not present in policy. Requires human analysis"

        recommendation = state.get("recommendation")
        if isinstance(recommendation, str) and recommendation:
            return recommendation

        support_status = state.get("support_status")
        if support_status is None:
            support_status = self.tool_registry.invoke("check_tech_support", state["policy"], tech_name)
            state["support_status"] = support_status

        if support_status == "unknown":
            return self.tool_registry.invoke("generate_recommendation", {"status": "unknown", "tech_name": tech_name})
        if support_status == "unsupported":
            reason = state.get("reason")
            if not reason:
                reason = self.tool_registry.invoke("get_unsupported_reason", state["policy"], tech_name)
            return self.tool_registry.invoke(
                "generate_recommendation",
                {"status": "unsupported", "tech_name": tech_name, "reason": reason},
            )

        required_version = state.get("required_version")
        if not required_version:
            required_version = self.tool_registry.invoke("get_minimum_version", state["policy"], tech_name)
            state["required_version"] = required_version

        if state.get("intent") == "tech_version_check" and state.get("queried_version") and required_version:
            comparison = state.get("comparison")
            if not comparison:
                comparison = self.tool_registry.invoke("compare_versions", state.get("queried_version"), required_version)
            status = "supported-pass" if comparison == "pass" else "supported-upgrade"
            return self.tool_registry.invoke(
                "generate_recommendation",
                {
                    "status": status,
                    "tech_name": tech_name,
                    "queried_version": state.get("queried_version"),
                    "required_version": required_version,
                },
            )

        return self.tool_registry.invoke(
            "generate_recommendation",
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
                response = client.responses.create(
                    model=self.model,
                    input=[
                        {"role": "system", "content": PARSE_PROMPT},
                        {"role": "user", "content": user_query},
                    ],
                    temperature=0,
                    max_output_tokens=200,
                )
                text = (getattr(response, "output_text", None) or "").strip()
                if not text:
                    continue
                return self._parse_llm_result(text)
            except (ValidationError, json.JSONDecodeError):
                continue
            except Exception:
                return None

        return None

    @staticmethod
    def _parse_llm_result(output_text: str) -> TechQueryParseResult:
        cleaned = output_text.strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.strip("`")
            cleaned = cleaned.replace("json", "", 1).strip()

        payload = json.loads(cleaned)
        return TechQueryParseResult.model_validate(payload)
