from app.models.schema import AppCloudReadinessResponse, ArchitectureDoc, CloudReadinessSummary, RepoEvaluation
from app.tools.renderers import render_architecture_markdown, render_cloud_summary_markdown


def test_render_architecture_markdown_orders_sections_and_includes_mermaid() -> None:
    document = ArchitectureDoc(
        app_name="ride-sharing-app",
        overview="Overview",
        tech_stack_summary=["FastAPI"],
        functional_description="Functions",
        service_composition=["API"],
        interaction_patterns=["HTTP"],
        data_flow=["Request -> API"],
        architecture_summary="Summary",
        key_inferences=["Inference"],
        uncertainties=["Unknown"],
        mermaid_diagram="flowchart LR\\nClient-->API",
    )

    markdown = render_architecture_markdown(document)

    assert markdown.count("# Overview") == 1
    assert "# Architecture Diagram" in markdown
    assert "```mermaid" in markdown
    assert markdown.index("# Overview") < markdown.index("# Tech Stack Summary") < markdown.index("# Functional Description")


def test_render_cloud_summary_markdown_includes_structured_sections() -> None:
    response = AppCloudReadinessResponse(
        app_name="ride-sharing-app",
        summary=CloudReadinessSummary(
            overall_status="READY",
            summary="Cloud-ready.",
            blockers=[],
            upgrades_required=[],
            modernization_recommendations=["Adopt event-driven architecture"],
        ),
        repos=[RepoEvaluation(repo_name="api", tech_evaluation=[])],
    )

    markdown = render_cloud_summary_markdown(response)

    assert "Overall Status: READY" in markdown
    assert "## Blockers" in markdown
    assert "## Upgrades Required" in markdown
    assert "## Modernization Recommendations" in markdown
