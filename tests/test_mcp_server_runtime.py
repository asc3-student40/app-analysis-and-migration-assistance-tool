import io

from app.mcp import server as mcp_server


def test_handle_command_validation_errors(monkeypatch, tmp_path) -> None:
    policy = tmp_path / "policy.json"
    policy.write_text('{"supported_tech":{},"unsupported_tech":{}}', encoding="utf-8")
    srv = mcp_server.AppMCPServer(policy_path=policy)

    assert srv.handle_command({"action": "call_tool"}) == {"error": "Tool name is required"}
    assert srv.handle_command({"action": "call_tool", "name": "x", "arguments": []}) == {
        "error": "arguments must be an object"
    }
    listed = srv.handle_command({"action": "list_tools"})
    assert "tools" in listed
    assert "check_tech_support" in listed["tools"]
    assert srv.handle_command({"action": "nope"}) == {"error": "Unsupported action. Use list_tools or call_tool."}


def test_handle_command_catches_tool_error(monkeypatch, tmp_path) -> None:
    policy = tmp_path / "policy.json"
    policy.write_text('{"supported_tech":{},"unsupported_tech":{}}', encoding="utf-8")
    srv = mcp_server.AppMCPServer(policy_path=policy)
    srv.registry.register("boom", lambda: (_ for _ in ()).throw(ValueError("bad tool")))

    response = srv.handle_command({"action": "call_tool", "name": "boom", "arguments": {}})

    assert response == {"error": "bad tool"}


def test_run_stdio_handles_invalid_json_and_valid_command(monkeypatch, tmp_path) -> None:
    policy = tmp_path / "policy.json"
    policy.write_text('{"supported_tech":{},"unsupported_tech":{}}', encoding="utf-8")
    srv = mcp_server.AppMCPServer(policy_path=policy)

    fake_in = io.StringIO("not-json\n{\"action\":\"list_tools\"}\n")
    fake_out = io.StringIO()
    monkeypatch.setattr(mcp_server.sys, "stdin", fake_in)
    monkeypatch.setattr(mcp_server.sys, "stdout", fake_out)

    code = mcp_server.run_stdio(srv)
    lines = [line for line in fake_out.getvalue().splitlines() if line.strip()]

    assert code == 0
    assert "Invalid JSON input" in lines[0]
    assert "tools" in lines[1]


def test_main_stdio_and_help_paths(monkeypatch, tmp_path, capsys) -> None:
    policy = tmp_path / "policy.json"
    policy.write_text('{"supported_tech":{},"unsupported_tech":{}}', encoding="utf-8")

    monkeypatch.setattr(mcp_server, "run_stdio", lambda _srv: 7)
    assert mcp_server.main(["--policy-path", str(policy), "--stdio"]) == 7

    assert mcp_server.main(["--policy-path", str(policy)]) == 0
    assert "Run local app MCP server" in capsys.readouterr().out
