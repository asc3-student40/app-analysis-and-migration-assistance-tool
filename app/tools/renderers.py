from app.models.schema import AppCloudReadinessResponse, ArchitectureDoc


def _bullet_list(items: list[str]) -> str:
    cleaned = [item.strip() for item in items if isinstance(item, str) and item.strip()]
    if not cleaned:
        return "- None"
    return "\n".join(f"- {item}" for item in cleaned)


def render_architecture_markdown(document: ArchitectureDoc) -> str:
    sections = [
        "# Overview",
        document.overview.strip(),
        "",
        "# Tech Stack Summary",
        _bullet_list(document.tech_stack_summary),
        "",
        "# Functional Description",
        document.functional_description.strip(),
        "",
        "# Service Composition",
        _bullet_list(document.service_composition),
        "",
        "# Interaction Patterns",
        _bullet_list(document.interaction_patterns),
        "",
        "# Data Flow",
        _bullet_list(document.data_flow),
        "",
        "# Architecture Diagram",
        "```mermaid",
        document.mermaid_diagram.strip(),
        "```",
        "",
        "# Architecture Summary",
        document.architecture_summary.strip(),
        "",
        "# Key Inferences",
        _bullet_list(document.key_inferences),
        "",
        "# Uncertainties",
        _bullet_list(document.uncertainties),
    ]
    return "\n".join(sections).strip() + "\n"


def render_cloud_summary_markdown(response: AppCloudReadinessResponse) -> str:
    summary = response.summary
    lines = [
        f"# Cloud Readiness: {response.app_name}",
        "",
        f"Overall Status: {summary.overall_status}",
        "",
        "## Summary",
        summary.summary.strip(),
        "",
        "## Blockers",
        _bullet_list(summary.blockers),
        "",
        "## Upgrades Required",
        _bullet_list(summary.upgrades_required),
        "",
        "## Modernization Recommendations",
        _bullet_list(summary.modernization_recommendations),
    ]
    return "\n".join(lines).strip() + "\n"
