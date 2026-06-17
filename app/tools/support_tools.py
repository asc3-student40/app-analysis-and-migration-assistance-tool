import re
from typing import Any


def _normalize_name(value: str) -> str:
    """Normalize a technology name for case/whitespace-insensitive matching."""
    return re.sub(r"\s+", " ", value.strip()).lower()


def _resolve_supported_name(policy: dict[str, Any], tech_name: str) -> str | None:
    """Resolve a user-provided name to a canonical supported-tech key."""
    supported = policy.get("supported_tech", {})
    if not isinstance(supported, dict):
        return None

    normalized = _normalize_name(tech_name)
    for candidate in supported.keys():
        if isinstance(candidate, str) and _normalize_name(candidate) == normalized:
            return candidate
    return None


def _resolve_unsupported_name(policy: dict[str, Any], tech_name: str) -> str | None:
    """Resolve a user-provided name to a canonical unsupported-tech key."""
    unsupported = policy.get("unsupported_tech", {})
    if not isinstance(unsupported, dict):
        return None

    normalized = _normalize_name(tech_name)
    for candidate in unsupported.keys():
        if isinstance(candidate, str) and _normalize_name(candidate) == normalized:
            return candidate
    return None


def check_tech_support(policy: dict[str, Any], tech_name: str) -> str:
    """Classify whether a technology is supported for cloud migration.

    Args:
        policy: Policy object with supported/unsupported technology maps.
        tech_name: Technology name extracted from a user query.

    Returns:
        One of: "supported", "unsupported", or "unknown".

    Few-shot examples:
        Input: tech_name="Java"
        Output: "supported"

        Input: tech_name="Struts"
        Output: "unsupported"

        Input: tech_name="SomeNewToolX"
        Output: "unknown"
    """
    if _resolve_supported_name(policy, tech_name):
        return "supported"
    if _resolve_unsupported_name(policy, tech_name):
        return "unsupported"
    return "unknown"


def get_minimum_version(policy: dict[str, Any], tech_name: str) -> str | None:
    """Return the recommended minimum version for a supported technology.

    Few-shot examples:
        Input: user asks "what version of spring boot is recommended to move to cloud?"
        Tool call: get_minimum_version(policy, "Spring Boot")
        Output: "3.3"

        Swagger example:
        GET /tech-query?query=what%20version%20of%20spring%20boot%20is%20recommended%20to%20move%20to%20cloud%3F
    """
    resolved = _resolve_supported_name(policy, tech_name)
    if resolved is None:
        return None

    supported = policy.get("supported_tech", {})
    details = supported.get(resolved, {}) if isinstance(supported, dict) else {}
    if not isinstance(details, dict):
        return None

    raw = details.get("min_version")
    if isinstance(raw, str) and raw.strip():
        return raw.strip()
    return None


def get_unsupported_reason(policy: dict[str, Any], tech_name: str) -> str | None:
    """Return the policy reason explaining why a technology is unsupported."""
    resolved = _resolve_unsupported_name(policy, tech_name)
    if resolved is None:
        return None

    unsupported = policy.get("unsupported_tech", {})
    details = unsupported.get(resolved, {}) if isinstance(unsupported, dict) else {}
    if not isinstance(details, dict):
        return None

    raw = details.get("reason")
    if isinstance(raw, str) and raw.strip():
        return raw.strip()
    return None


def _to_version_tuple(version: str) -> tuple[int, ...] | None:
    """Extract numeric chunks from version text and return as tuple."""
    nums = re.findall(r"\d+", version)
    if not nums:
        return None
    return tuple(int(part) for part in nums)


def compare_versions(current_version: str, required_version: str) -> str:
    """Compare user/runtime version against required policy version.

    Returns:
        "pass" if current_version >= required_version, otherwise "fail".

    Few-shot examples:
        Input: current_version="17", required_version="21"
        Output: "fail"

        Input: current_version="21", required_version="21"
        Output: "pass"

        Input: user asks "i use java 17 in my app, can my app move to cloud?"
        Tool calls:
            check_tech_support(policy, "Java") -> "supported"
            get_minimum_version(policy, "Java") -> "21"
            compare_versions("17", "21") -> "fail"
        Outcome: upgrade recommendation should be returned.
    """
    current_tuple = _to_version_tuple(current_version)
    required_tuple = _to_version_tuple(required_version)

    if current_tuple is None or required_tuple is None:
        # Non-numeric requirements like latest/ES2021 are treated as needing review.
        return "fail"

    max_len = max(len(current_tuple), len(required_tuple))
    current_padded = current_tuple + (0,) * (max_len - len(current_tuple))
    required_padded = required_tuple + (0,) * (max_len - len(required_tuple))

    return "pass" if current_padded >= required_padded else "fail"


def generate_recommendation(evaluation: dict[str, Any]) -> str:
    """Build final human-readable guidance for chat and API responses.

    The evaluator should pass a status in:
    - supported-pass
    - supported-upgrade
    - supported-no-version
    - unsupported
    - unknown (fallback)

    Few-shot examples:
        Input: {"status": "supported-upgrade", "tech_name": "Java", "required_version": "21"}
        Output: "⚠️ Upgrade Required: Upgrade Java to version 21 for cloud readiness"

        Input: {"status": "supported-no-version", "tech_name": "Spring Boot", "required_version": "3.3"}
        Output: "✅ Supported: Spring Boot is supported. Recommended version: 3.3+"

        Input: {"status": "unknown", "tech_name": "SomeNewToolX"}
        Output: "❓ Unknown: Technology not present in policy. Requires human analysis"

        Swagger examples:
        GET /tech-query?query=i%20use%20java%2017%20in%20my%20app%2C%20can%20my%20app%20move%20to%20cloud%3F
        GET /tech-query?query=what%20version%20of%20spring%20boot%20is%20recommended%20to%20move%20to%20cloud%3F
    """
    status = evaluation.get("status")
    tech_name = evaluation.get("tech_name", "Technology")
    queried_version = evaluation.get("queried_version")
    required_version = evaluation.get("required_version")
    reason = evaluation.get("reason")

    if status == "supported-pass":
        return f"✅ Supported: {tech_name} {queried_version} is supported and ready for cloud migration"

    if status == "supported-upgrade":
        return f"⚠️ Upgrade Required: Upgrade {tech_name} to version {required_version} for cloud readiness"

    if status == "supported-no-version":
        suffix = f"{required_version}+" if required_version else "policy-defined minimum"
        return f"✅ Supported: {tech_name} is supported. Recommended version: {suffix}"

    if status == "unsupported":
        detail = f" Reason: {reason}" if isinstance(reason, str) and reason else ""
        return f"❌ Not Supported: {tech_name} is not supported for cloud migration.{detail}"

    return "❓ Unknown: Technology not present in policy. Requires human analysis"
