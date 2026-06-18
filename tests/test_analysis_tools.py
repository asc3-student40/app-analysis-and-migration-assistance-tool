import pytest

from app.tools.analysis_tools import derive_app_name, load_markdown_files, merge_documents, prepare_agent_input


def test_derive_app_name_removes_org_and_team_suffix() -> None:
    assert derive_app_name("cloud-mins-demo/ride-sharing-app-team") == "ride-sharing-app"


def test_derive_app_name_preserves_name_without_team_suffix() -> None:
    assert derive_app_name("cloud-mins-demo/ride-sharing-app") == "ride-sharing-app"


def test_load_markdown_files_returns_sorted_file_contents(tmp_path) -> None:
    docs_folder = tmp_path / "docs"
    docs_folder.mkdir()
    (docs_folder / "b.md").write_text("second", encoding="utf-8")
    (docs_folder / "a.md").write_text("first", encoding="utf-8")
    (docs_folder / "skip.txt").write_text("skip", encoding="utf-8")

    assert load_markdown_files(docs_folder) == ["first", "second"]


def test_load_markdown_files_raises_for_missing_folder(tmp_path) -> None:
    with pytest.raises(FileNotFoundError, match="Markdown documentation folder not found"):
        load_markdown_files(tmp_path / "missing")


def test_merge_documents_combines_non_empty_docs() -> None:
    assert merge_documents([" one ", "", "two"]) == "one\n\n---\n\ntwo"


def test_prepare_agent_input_preserves_tech_stack_and_merges_docs() -> None:
    tech_stack = {"team": "cloud-mins-demo/ride-sharing-app-team", "results": []}

    result = prepare_agent_input(tech_stack, ["# Readme", "## Notes"])

    assert result == {
        "tech_stack": tech_stack,
        "documentation": "# Readme\n\n---\n\n## Notes",
    }