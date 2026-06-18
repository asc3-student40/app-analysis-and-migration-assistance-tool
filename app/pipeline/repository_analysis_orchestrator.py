import json
from pathlib import Path
from typing import Any, Dict, Optional

from app.agents.repository_analysis_agent import RepositoryAnalysisAgent
from app.tools.analysis_tools import derive_app_name, load_markdown_files
from app.tools.renderers import render_architecture_markdown


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_MOCK_DATA_ROOT = PROJECT_ROOT / "app" / "mock_data"
DEFAULT_OUTPUT_DIR = PROJECT_ROOT / "output"


def load_tech_stack_json(team_name: str, mock_data_root: Path = DEFAULT_MOCK_DATA_ROOT) -> Dict[str, Any]:
    app_name = derive_app_name(team_name)
    tech_stack_path = mock_data_root / app_name / "tech_stack.json"

    if not tech_stack_path.exists():
        raise FileNotFoundError(f"Tech stack JSON not found: {tech_stack_path}")

    try:
        payload = json.loads(tech_stack_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"Tech stack JSON is invalid: {tech_stack_path}") from exc

    if not isinstance(payload, dict):
        raise ValueError(f"Tech stack JSON must contain an object: {tech_stack_path}")

    return payload


def run_repository_analysis(
    team_name: str,
    agent: Optional[RepositoryAnalysisAgent] = None,
    mock_data_root: Path = DEFAULT_MOCK_DATA_ROOT,
    output_dir: Path = DEFAULT_OUTPUT_DIR,
    request_id: str | None = None,
) -> str:
    tech_stack = load_tech_stack_json(team_name, mock_data_root=mock_data_root)
    mapped_team = str(tech_stack.get("team") or team_name)
    app_name = derive_app_name(mapped_team)
    docs_folder = mock_data_root / app_name / "docs"
    docs = load_markdown_files(docs_folder)

    analysis_agent = agent or RepositoryAnalysisAgent(request_id=request_id)
    architecture_doc = analysis_agent.generate_architecture_document(tech_stack, docs)
    markdown = render_architecture_markdown(architecture_doc)

    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"{app_name}_architecture.md"
    output_path.write_text(markdown, encoding="utf-8")

    return markdown