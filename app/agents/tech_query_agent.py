import re
from typing import Any

from app.mcp.tool_registry import ToolRegistry


class TechQueryAgent:
    def __init__(self, tool_registry: ToolRegistry) -> None:
        self.tool_registry = tool_registry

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

        intent = self.classify_intent(query)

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

        tech_name, queried_version = self.parse_query(query)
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
