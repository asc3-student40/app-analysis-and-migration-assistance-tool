import json
from typing import Any, Dict, List, Optional

from pydantic import ValidationError, TypeAdapter

from app.config import settings
from app.models.schema import LLMTechItem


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
    adapter = TypeAdapter(LLMTechItem)
    for candidate in parsed:
        try:
            item = adapter.validate_python(candidate)
        except ValidationError:
            continue
        normalized.append({"name": item.name.strip(), "version": item.version.strip() if item.version else None})

    return normalized


def extract_tech_stack_llm(readme: str, client: Any | None = None) -> List[Dict[str, Optional[str]]]:
    if not readme or not settings.OPENAI_API_KEY:
        return []

    llm_client = client
    if llm_client is None:
        try:
            from openai import OpenAI
        except ImportError:
            return []

        llm_client = OpenAI(api_key=settings.OPENAI_API_KEY)

    for _ in range(2):
        try:
            response = llm_client.responses.create(
                model="gpt-4.1-mini",
                input=[
                    {"role": "system", "content": PROMPT},
                    {"role": "user", "content": readme},
                ],
                max_output_tokens=500,
                temperature=0,
            )
            raw_text = (response.output_text or "").strip()
        except Exception:
            continue

        parsed = _safe_parse_items(raw_text)
        if parsed:
            return parsed

    return []
