import json
import re
from typing import Any

from pydantic import ValidationError

from app.config import settings
from app.mcp.tool_registry import ToolRegistry
from app.models.schema import TechQueryParseResult


PARSE_PROMPT = (
    "Classify the user query into one intent and extract entities. "
    "Return ONLY JSON with fields: intent, tech_name, version. "
    "Allowed intent values: tech_version_check, tech_only_check, list_supported, list_unsupported. "
    "If a field is unavailable set it to null."
)


class TechQueryAgent:
    def __init__(
        self,
        tool_registry: ToolRegistry,
        model: str = "gpt-4.1-mini",
        client: Any | None = None,
        enable_llm_parse: bool = False,
    ) -> None:
        self.tool_registry = tool_registry
        self.model = model
        self.client = client
        self.enable_llm_parse = enable_llm_parse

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
