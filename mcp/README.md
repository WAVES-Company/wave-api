# WAVE Connect MCP

Local MCP server for WAVE. Claude Desktop / Cursor / other MCP hosts **start the
server themselves** from the config — the user does not run it manually.

WAVE app must stay **open and active** while tools run.

## For WAVE users (easiest)

1. In WAVE: generate an API key → **Copy MCP config**.
2. On the computer: install [uv](https://docs.astral.sh/uv/) once  
   (`curl -LsSf https://astral.sh/uv/install.sh | sh`).
3. Paste the JSON into:
   - **Claude Desktop** → `claude_desktop_config.json`
   - **Cursor** → `.cursor/mcp.json` or Settings → MCP
4. Restart the AI app. Ask it to show your WAVE goals.

The host will run something like:

```text
uvx --from git+https://github.com/WAVES-Company/wave.git#subdirectory=mcp wave-connect-mcp
```

No clone, no venv by hand — `uvx` downloads and launches the server.

### Ready config (replace the key)

```json
{
  "mcpServers": {
    "wave-connect": {
      "command": "uvx",
      "args": [
        "--from",
        "git+https://github.com/WAVES-Company/wave.git#subdirectory=mcp",
        "wave-connect-mcp"
      ],
      "env": {
        "WAVE_API_KEY": "wave_sk_YOUR_KEY"
      }
    }
  }
}
```

Claude Desktop paths:

- macOS: `~/Library/Application Support/Claude/claude_desktop_config.json`
- Windows: `%APPDATA%\Claude\claude_desktop_config.json`
- Linux: `~/.config/Claude/claude_desktop_config.json`

## Dev (this repo)

```bash
cd mcp
python3 -m venv .venv
.venv/bin/pip install -e .
WAVE_API_KEY=wave_sk_... .venv/bin/wave-connect-mcp
```

## Tools

Read: `get_goals`, `get_money_goals`, `get_tasks`, `get_planner_tasks`, `get_stats`  
Write: goals / money goals / goal tasks / planner  
Generic: `wave_call`, `wave_batch`

OpenAPI: https://waves-company.github.io/wave-api/openapi.yaml

## Notes

- Does not work in plain ChatGPT / Claude **website** without MCP.
- Keep the API key private; regenerate in WAVE if it leaks.
- `mcp/` must be on the default branch of `WAVES-Company/wave` for `uvx` git installs.
