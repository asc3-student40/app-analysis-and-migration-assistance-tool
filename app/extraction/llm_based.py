import json
from typing import Dict, List, Optional

from app.config import settings


PROMPT = (
    "Extract all technologies and their versions used in this project.\n"
    "Return ONLY a JSON array of objects with fields 'name' and 'version'.\n"
    "If version is not mentioned, set it to null."
)


def _safe_parse_items(raw_content: str) -> List[Dict[str, Optional[str]]]:
    try:
        parsed = json.loads(raw_content)
    except json.JSONDecodeError:
        return []

    if not isinstance(parsed, list):
        return []

    normalized: List[Dict[str, Optional[str]]] = []
    for item in parsed:
        if not isinstance(item, dict):
            continue

        name = item.get("name")
        version = item.get("version")

        if not isinstance(name, str) or not name.strip():
            continue
        if version is not None and not isinstance(version, str):
            continue

        normalized.append({"name": name.strip(), "version": version.strip() if isinstance(version, str) else None})

    return normalized


def extract_tech_stack_llm(readme: str) -> List[Dict[str, Optional[str]]]:
    if not readme or not settings.OPENAI_API_KEY:
        return []

    try:
        from openai import OpenAI
    except ImportError:
        return []

    try:
        client = OpenAI(api_key=settings.OPENAI_API_KEY)
        response = client.responses.create(
            model="gpt-4.1-mini",
            input=[
                {"role": "system", "content": PROMPT},
                {"role": "user", "content": readme},
            ],
            max_output_tokens=500,
        )
        raw_text = response.output_text or ""
    except Exception:
        return []

    return _safe_parse_items(raw_text)
