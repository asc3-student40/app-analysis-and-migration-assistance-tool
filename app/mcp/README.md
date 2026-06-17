# Local MCP Server Usage

This project includes a local MCP-style server entrypoint at `app.mcp.server`.

## Run API

```powershell
uvicorn app.main:app --reload --port 8001
```

## Run MCP server (stdio)

```powershell
python -m app.mcp.server --stdio
```

## List MCP tools

```powershell
python -m app.mcp.server --list-tools
```

## VS Code integration

Workspace config is in `.vscode/mcp.json` and launches:

```text
python -m app.mcp.server --stdio
```

If API requests return unexpected routes on a port, stop duplicate uvicorn processes and restart a single instance.
