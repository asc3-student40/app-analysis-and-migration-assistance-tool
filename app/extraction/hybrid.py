from typing import Dict, List, Optional

from app.extraction.llm_based import extract_tech_stack_llm
from app.extraction.rule_based import extract_tech_stack_rule_based


def _merge_items(
    primary: List[Dict[str, Optional[str]]], secondary: List[Dict[str, Optional[str]]]
) -> List[Dict[str, Optional[str]]]:
    merged: List[Dict[str, Optional[str]]] = []
    index_by_name: Dict[str, Dict[str, Optional[str]]] = {}

    for source in (primary, secondary):
        for item in source:
            name = item.get("name")
            if not isinstance(name, str) or not name.strip():
                continue

            normalized_name = name.strip().lower()
            version = item.get("version")
            existing = index_by_name.get(normalized_name)

            if existing is None:
                clean_item = {
                    "name": name.strip(),
                    "version": version if isinstance(version, str) else None,
                }
                index_by_name[normalized_name] = clean_item
                merged.append(clean_item)
                continue

            if existing.get("version") is None and isinstance(version, str) and version.strip():
                existing["version"] = version.strip()

    return merged


def extract_tech_stack_hybrid(readme: str, fallback_threshold: int = 2) -> List[Dict[str, Optional[str]]]:
    rule_items = extract_tech_stack_rule_based(readme)

    if len(rule_items) >= fallback_threshold:
        return _merge_items(rule_items, [])

    llm_items = extract_tech_stack_llm(readme)
    return _merge_items(rule_items, llm_items)
