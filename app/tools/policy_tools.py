import json
from pathlib import Path
from typing import Any


def load_policy(policy_path: str | Path) -> dict[str, Any]:
    """Load and validate cloud policy JSON.

    Args:
        policy_path: Path to the policy JSON file.

    Returns:
        Parsed policy object as a dictionary.

    Raises:
        FileNotFoundError: If the file path does not exist.
        ValueError: If the JSON root is not an object.

    Few-shot examples:
        Input: load_policy("app/mock_data/policies/cloud_requirements.json")
        Output: {"supported_tech": {...}, "unsupported_tech": {...}}

        Input: load_policy("missing.json")
        Output: FileNotFoundError("Policy JSON not found: missing.json")
    """
    path = Path(policy_path)
    if not path.exists():
        raise FileNotFoundError(f"Policy JSON not found: {path}")

    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)

    if not isinstance(data, dict):
        raise ValueError("Policy JSON must be an object")
    return data


def list_supported_technologies(policy: dict[str, Any]) -> list[dict[str, str | None]]:
    """List all technologies eligible for cloud migration.

    The result is normalized for UI and chat output use cases and sorted by
    technology name.

    Args:
        policy: Policy dictionary that may include `supported_tech`.

    Returns:
        List of items with `name` and `min_version` keys.

    Few-shot examples:
        Input: list_supported_technologies({"supported_tech": {"Java": {"min_version": "21"}}})
        Output: [{"name": "Java", "min_version": "21"}]

        Input: user asks "list all techstacks that are eligible to move to cloud."
        Output: use this function and render each item as "<name> (min <version>+)"

        Swagger example:
        GET /tech-query?query=List%20all%20techstacks%20that%20are%20eligible%20to%20move%20to%20cloud.
    """
    supported = policy.get("supported_tech", {})
    if not isinstance(supported, dict):
        return []

    rows: list[dict[str, str | None]] = []
    for tech_name, details in supported.items():
        if not isinstance(tech_name, str):
            continue
        min_version = None
        if isinstance(details, dict):
            raw_min = details.get("min_version")
            if isinstance(raw_min, str) and raw_min.strip():
                min_version = raw_min.strip()
        rows.append({"name": tech_name, "min_version": min_version})

    return sorted(rows, key=lambda item: item["name"].lower())


def list_unsupported_technologies(policy: dict[str, Any]) -> list[dict[str, str | None]]:
    """List all technologies not eligible for cloud migration.

    Args:
        policy: Policy dictionary that may include `unsupported_tech`.

    Returns:
        List of items with `name` and `reason` keys.

    Few-shot examples:
        Input: list_unsupported_technologies({"unsupported_tech": {"Struts": {"reason": "Deprecated"}}})
        Output: [{"name": "Struts", "reason": "Deprecated"}]

        Input: user asks "list all techstacks that are not eligible to move to cloud."
        Output: use this function and render each item as "<name>: <reason>"

        Swagger example:
        GET /tech-query?query=List%20all%20techstacks%20that%20are%20not%20eligible%20to%20move%20to%20cloud.
    """
    unsupported = policy.get("unsupported_tech", {})
    if not isinstance(unsupported, dict):
        return []

    rows: list[dict[str, str | None]] = []
    for tech_name, details in unsupported.items():
        if not isinstance(tech_name, str):
            continue
        reason = None
        if isinstance(details, dict):
            raw_reason = details.get("reason")
            if isinstance(raw_reason, str) and raw_reason.strip():
                reason = raw_reason.strip()
        rows.append({"name": tech_name, "reason": reason})

    return sorted(rows, key=lambda item: item["name"].lower())
