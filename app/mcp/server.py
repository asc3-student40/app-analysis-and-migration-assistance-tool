import argparse
import json
import sys
from pathlib import Path
from typing import Any

from app.mcp.tool_registry import ToolRegistry
from app.pipeline.app_cloud_readiness_orchestrator import run_app_cloud_readiness
from app.pipeline.repository_analysis_orchestrator import run_repository_analysis
from app.tools.policy_tools import load_policy, list_supported_technologies, list_unsupported_technologies
from app.tools.support_tools import (
    check_tech_support,
    compare_versions,
    generate_recommendation,
    get_minimum_version,
    get_unsupported_reason,
)


DEFAULT_POLICY_PATH = Path(__file__).resolve().parents[1] / "mock_data" / "policies" / "cloud_requirements.json"


class AppMCPServer:
    """Lightweight MCP-style server exposing app policy tools over stdio."""

    def __init__(self, policy_path: str | Path = DEFAULT_POLICY_PATH) -> None:
        self.policy_path = Path(policy_path)
        self.policy = load_policy(self.policy_path)
        self.registry = ToolRegistry()
        self._register_tools()

    def _register_tools(self) -> None:
        self.registry.register("check_tech_support", lambda tech_name: check_tech_support(self.policy, tech_name))
        self.registry.register("get_minimum_version", lambda tech_name: get_minimum_version(self.policy, tech_name))
        self.registry.register("compare_versions", compare_versions)
        self.registry.register("generate_recommendation", generate_recommendation)
        self.registry.register("list_supported_technologies", lambda: list_supported_technologies(self.policy))
        self.registry.register("list_unsupported_technologies", lambda: list_unsupported_technologies(self.policy))
        self.registry.register("get_unsupported_reason", lambda tech_name: get_unsupported_reason(self.policy, tech_name))
        self.registry.register("run_repository_analysis", lambda team_name: run_repository_analysis(team_name))
        self.registry.register("run_app_cloud_readiness", lambda team_name: run_app_cloud_readiness(team_name))

    def list_tools(self) -> list[str]:
        return self.registry.names()

    def call_tool(self, tool_name: str, arguments: dict[str, Any] | None = None) -> Any:
        args = arguments or {}
        return self.registry.invoke(tool_name, **args)

    def handle_command(self, command: dict[str, Any]) -> dict[str, Any]:
        action = command.get("action")
        if action == "list_tools":
            return {"tools": self.list_tools()}

        if action == "call_tool":
            tool_name = command.get("name")
            if not isinstance(tool_name, str) or not tool_name:
                return {"error": "Tool name is required"}
            arguments = command.get("arguments", {})
            if not isinstance(arguments, dict):
                return {"error": "arguments must be an object"}
            try:
                result = self.call_tool(tool_name=tool_name, arguments=arguments)
            except Exception as exc:  # noqa: BLE001
                return {"error": str(exc)}
            return {"result": result}

        return {"error": "Unsupported action. Use list_tools or call_tool."}


def run_stdio(server: AppMCPServer) -> int:
    for line in sys.stdin:
        text = line.strip()
        if not text:
            continue
        try:
            payload = json.loads(text)
        except json.JSONDecodeError:
            sys.stdout.write(json.dumps({"error": "Invalid JSON input"}) + "\n")
            sys.stdout.flush()
            continue

        response = server.handle_command(payload)
        sys.stdout.write(json.dumps(response) + "\n")
        sys.stdout.flush()

    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run local app MCP server")
    parser.add_argument("--policy-path", default=str(DEFAULT_POLICY_PATH), help="Path to cloud requirements policy JSON")
    parser.add_argument(
        "--list-tools",
        action="store_true",
        help="Print registered tools as JSON and exit",
    )
    parser.add_argument(
        "--stdio",
        action="store_true",
        help="Run in stdio mode and accept line-delimited JSON commands",
    )

    args = parser.parse_args(argv)
    server = AppMCPServer(policy_path=args.policy_path)

    if args.list_tools:
        sys.stdout.write(json.dumps({"tools": server.list_tools()}) + "\n")
        return 0

    if args.stdio:
        return run_stdio(server)

    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
