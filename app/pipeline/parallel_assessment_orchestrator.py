import io
import sys
import threading
from contextlib import redirect_stdout
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Optional
from uuid import uuid4

from app.mcp.server import AppMCPServer


class _StdoutTee:
    """Mirror writes to terminal and an in-memory buffer for API responses."""

    def __init__(self, primary: Any, secondary: io.StringIO) -> None:
        self._primary = primary
        self._secondary = secondary
        self._lock = threading.Lock()

    def write(self, text: str) -> int:
        with self._lock:
            self._primary.write(text)
            self._secondary.write(text)
        return len(text)

    def flush(self) -> None:
        with self._lock:
            self._primary.flush()
            self._secondary.flush()


def run_parallel_assessment_via_mcp(team_name: str, server: Optional[AppMCPServer] = None) -> dict[str, Any]:
    """Run both assessment agents in parallel through the local MCP tool interface."""
    query = (team_name or "").strip()
    if not query:
        raise ValueError("Team name is required")

    mcp_server = server or AppMCPServer()
    request_id = f"assessment-{uuid4().hex[:8]}"
    logs_buffer = io.StringIO()
    tee = _StdoutTee(sys.stdout, logs_buffer)

    with redirect_stdout(tee):
        with ThreadPoolExecutor(max_workers=2) as executor:
            analysis_future = executor.submit(
                mcp_server.call_tool,
                "run_repository_analysis",
                {"team_name": query, "request_id": request_id},
            )
            readiness_future = executor.submit(
                mcp_server.call_tool,
                "run_app_cloud_readiness",
                {"team_name": query, "request_id": request_id},
            )

            architecture_markdown = analysis_future.result()
            cloud_readiness = readiness_future.result()

    logs = [line for line in logs_buffer.getvalue().splitlines() if line.strip()]

    return {
        "team_name": query,
        "request_id": request_id,
        "architecture_analysis": architecture_markdown,
        "cloud_readiness": cloud_readiness,
        "logs": logs,
    }
