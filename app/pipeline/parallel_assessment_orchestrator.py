from concurrent.futures import ThreadPoolExecutor
from typing import Any, Optional

from app.mcp.server import AppMCPServer


def run_parallel_assessment_via_mcp(team_name: str, server: Optional[AppMCPServer] = None) -> dict[str, Any]:
    """Run both assessment agents in parallel through the local MCP tool interface."""
    query = (team_name or "").strip()
    if not query:
        raise ValueError("Team name is required")

    mcp_server = server or AppMCPServer()

    with ThreadPoolExecutor(max_workers=2) as executor:
        analysis_future = executor.submit(
            mcp_server.call_tool,
            "run_repository_analysis",
            {"team_name": query},
        )
        readiness_future = executor.submit(
            mcp_server.call_tool,
            "run_app_cloud_readiness",
            {"team_name": query},
        )

        architecture_markdown = analysis_future.result()
        cloud_readiness = readiness_future.result()

    return {
        "team_name": query,
        "architecture_analysis": architecture_markdown,
        "cloud_readiness": cloud_readiness,
    }
