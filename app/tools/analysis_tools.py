from pathlib import Path
from typing import Any, Dict, List


def derive_app_name(team: str) -> str:
    if not team or not team.strip():
        raise ValueError("Team name is required to derive an app name.")

    app_name = team.strip().rstrip("/").split("/")[-1]
    if app_name.endswith("-team"):
        app_name = app_name[: -len("-team")]

    if not app_name:
        raise ValueError(f"Unable to derive app name from team '{team}'.")

    return app_name


def load_markdown_files(folder_path: str | Path) -> List[str]:
    folder = Path(folder_path)
    if not folder.exists() or not folder.is_dir():
        raise FileNotFoundError(f"Markdown documentation folder not found: {folder}")

    documents = []
    for markdown_file in sorted(folder.glob("*.md")):
        documents.append(markdown_file.read_text(encoding="utf-8"))

    if not documents:
        raise FileNotFoundError(f"No markdown files found in documentation folder: {folder}")

    return documents


def merge_documents(docs: List[str]) -> str:
    cleaned_docs = [doc.strip() for doc in docs if doc and doc.strip()]
    return "\n\n---\n\n".join(cleaned_docs)


def prepare_agent_input(tech_stack: Dict[str, Any], docs: List[str]) -> Dict[str, Any]:
    return {
        "tech_stack": tech_stack,
        "documentation": merge_documents(docs),
    }