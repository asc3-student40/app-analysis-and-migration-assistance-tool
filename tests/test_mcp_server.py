import json

from app.mcp.server import AppMCPServer, main


def test_mcp_server_exposes_required_tools(tmp_path) -> None:
    policy_path = tmp_path / "policy.json"
    policy_path.write_text(
        json.dumps(
            {
                "supported_tech": {"Java": {"min_version": "21"}},
                "unsupported_tech": {"Struts": {"reason": "Deprecated"}},
            }
        ),
        encoding="utf-8",
    )

    server = AppMCPServer(policy_path=policy_path)

    assert set(server.list_tools()) >= {
        "check_tech_support",
        "get_minimum_version",
        "compare_versions",
        "generate_recommendation",
        "list_supported_technologies",
        "list_unsupported_technologies",
        "run_repository_analysis",
        "run_app_cloud_readiness",
    }


def test_mcp_server_tools_are_callable(tmp_path) -> None:
    policy_path = tmp_path / "policy.json"
    policy_path.write_text(
        json.dumps(
            {
                "supported_tech": {"Java": {"min_version": "21"}},
                "unsupported_tech": {"Struts": {"reason": "Deprecated"}},
            }
        ),
        encoding="utf-8",
    )

    server = AppMCPServer(policy_path=policy_path)

    assert server.call_tool("check_tech_support", {"tech_name": "Java"}) == "supported"
    assert server.call_tool("compare_versions", {"current_version": "21", "required_version": "21"}) == "pass"
    assert server.call_tool("list_supported_technologies") == [{"name": "Java", "min_version": "21"}]


def test_mcp_server_main_lists_tools(tmp_path, capsys) -> None:
    policy_path = tmp_path / "policy.json"
    policy_path.write_text(
        json.dumps(
            {
                "supported_tech": {"Java": {"min_version": "21"}},
                "unsupported_tech": {},
            }
        ),
        encoding="utf-8",
    )

    exit_code = main(["--policy-path", str(policy_path), "--list-tools"])
    output = capsys.readouterr().out

    assert exit_code == 0
    payload = json.loads(output)
    assert "check_tech_support" in payload["tools"]
