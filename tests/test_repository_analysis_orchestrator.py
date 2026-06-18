import json

import pytest

from app.models.schema import ArchitectureDoc
from app.pipeline.repository_analysis_orchestrator import load_tech_stack_json, run_repository_analysis


class FakeAgent:
    def __init__(self) -> None:
        self.calls = []

    def generate_architecture_document(self, tech_stack, docs):
        self.calls.append((tech_stack, docs))
        return ArchitectureDoc(
            app_name="ride-sharing-app",
            overview="Ride sharing overview",
            tech_stack_summary=["FastAPI"],
            functional_description="Handles rides",
            service_composition=["API"],
            interaction_patterns=["HTTP"],
            data_flow=["Request -> API"],
            architecture_summary="Service-based",
            key_inferences=["Python backend"],
            uncertainties=["Queue usage unclear"],
            mermaid_diagram="flowchart LR\nClient-->API",
        )


def _write_mock_app(mock_data_root, app_name: str = "ride-sharing-app") -> None:
    app_folder = mock_data_root / app_name
    docs_folder = app_folder / "docs"
    docs_folder.mkdir(parents=True)
    (app_folder / "tech_stack.json").write_text(
        json.dumps({"team": "cloud-mins-demo/ride-sharing-app-team", "results": []}),
        encoding="utf-8",
    )
    (docs_folder / "readme.md").write_text("# Ride Sharing", encoding="utf-8")


def test_load_tech_stack_json_uses_derived_app_name(tmp_path) -> None:
    mock_data_root = tmp_path / "mock_data"
    _write_mock_app(mock_data_root)

    result = load_tech_stack_json("cloud-mins-demo/ride-sharing-app-team", mock_data_root=mock_data_root)

    assert result["team"] == "cloud-mins-demo/ride-sharing-app-team"


def test_run_repository_analysis_saves_output(tmp_path) -> None:
    mock_data_root = tmp_path / "mock_data"
    output_dir = tmp_path / "output"
    _write_mock_app(mock_data_root)
    agent = FakeAgent()

    result = run_repository_analysis(
        "cloud-mins-demo/ride-sharing-app-team",
        agent=agent,
        mock_data_root=mock_data_root,
        output_dir=output_dir,
    )

    assert result.startswith("# Overview")
    assert "# Architecture Diagram" in result
    assert (output_dir / "ride-sharing-app_architecture.md").read_text(encoding="utf-8") == result
    assert agent.calls[0][0]["team"] == "cloud-mins-demo/ride-sharing-app-team"
    assert agent.calls[0][1] == ["# Ride Sharing"]


def test_run_repository_analysis_raises_for_missing_tech_stack_json(tmp_path) -> None:
    with pytest.raises(FileNotFoundError, match="Tech stack JSON not found"):
        run_repository_analysis("cloud-mins-demo/missing-team", agent=FakeAgent(), mock_data_root=tmp_path)


def test_run_repository_analysis_raises_for_missing_docs_folder(tmp_path) -> None:
    app_folder = tmp_path / "ride-sharing-app"
    app_folder.mkdir()
    (app_folder / "tech_stack.json").write_text(
        json.dumps({"team": "cloud-mins-demo/ride-sharing-app-team", "results": []}),
        encoding="utf-8",
    )

    with pytest.raises(FileNotFoundError, match="Markdown documentation folder not found"):
        run_repository_analysis("cloud-mins-demo/ride-sharing-app-team", agent=FakeAgent(), mock_data_root=tmp_path)