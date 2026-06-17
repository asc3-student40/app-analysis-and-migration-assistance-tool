import re
from typing import Dict, List, Optional, Tuple

from app.constants.tech_keywords import TECH_KEYWORDS


SECTION_HEADERS = ("tech stack", "built with")


def _find_relevant_text(readme: str) -> str:
    lines = readme.splitlines()
    captured: List[str] = []
    in_target = False

    for raw_line in lines:
        line = raw_line.strip()
        lower_line = line.lower()

        if lower_line.startswith("#"):
            heading_text = lower_line.lstrip("#").strip()
            in_target = any(header in heading_text for header in SECTION_HEADERS)
            continue

        if in_target and line:
            captured.append(line)

    if captured:
        return "\n".join(captured)

    return readme


def _extract_version(fragment: str) -> Optional[str]:
    patterns = [
        r"(?i)\bv?(\d+(?:\.\d+){0,2})\b",
        r"(?i)\bversion\s*(\d+(?:\.\d+){0,2})\b",
    ]
    for pattern in patterns:
        match = re.search(pattern, fragment)
        if match:
            return match.group(1)
    return None


def _match_keyword_with_version(text: str, keyword: str) -> List[Tuple[str, Optional[str], int, int]]:
    escaped = re.escape(keyword)
    pattern = re.compile(rf"(?i)\b{escaped}\b([^\n,;|()]{{0,20}})")
    matches: List[Tuple[str, Optional[str], int, int]] = []

    for match in pattern.finditer(text):
        suffix = match.group(1) or ""
        version = _extract_version(suffix)
        matches.append((keyword, version, match.start(), match.end()))

    return matches


def extract_tech_stack_rule_based(readme: str) -> List[Dict[str, Optional[str]]]:
    if not readme:
        return []

    relevant_text = _find_relevant_text(readme)
    ordered_results: List[Dict[str, Optional[str]]] = []
    by_name: Dict[str, Dict[str, Optional[str]]] = {}

    occupied_spans: List[Tuple[int, int]] = []

    for keyword in sorted(TECH_KEYWORDS, key=len, reverse=True):
        for name, version, start, end in _match_keyword_with_version(relevant_text, keyword):
            if any(not (end <= left or start >= right) for left, right in occupied_spans):
                continue

            existing = by_name.get(name.lower())
            if existing is None:
                item = {"name": name, "version": version}
                by_name[name.lower()] = item
                ordered_results.append(item)
                occupied_spans.append((start, end))
            elif existing.get("version") is None and version is not None:
                existing["version"] = version

    return ordered_results
