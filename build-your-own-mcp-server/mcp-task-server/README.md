# 🗂️ Task Manager MCP Server (Python)

A beginner-friendly **custom MCP (Model Context Protocol) server** written in Python.
It gives any MCP-compatible AI app (Claude Desktop, VS Code Copilot, Cursor, and more) a personal **task manager**,
plus a safe calculator and a timezone clock.

> 🎥 Built step by step on **Dhinesh Tech Lab**, where we learn by building.
> Video: _add your YouTube link here_

> ⚠️ **Uses MCP Python SDK v2.** In v2, `FastMCP` was renamed to **`MCPServer`**
> (`from mcp.server.mcpserver import MCPServer`). Many older tutorials still use the v1 import and fail with `ModuleNotFoundError`.

---

## ✨ What it exposes

MCP servers can expose three building blocks. This project uses all three:

| Type | Name | What it does |
|---|---|---|
| 🔧 Tool | `add_task` | Add a task with priority (`low`/`medium`/`high`) and an optional due date |
| 🔧 Tool | `list_tasks` | List `pending`, `done` or `all` tasks, sorted by priority and due date |
| 🔧 Tool | `complete_task` | Mark a task as done |
| 🔧 Tool | `delete_task` | Delete a task |
| 🔧 Tool | `search_tasks` | Search tasks by title |
| 🔧 Tool | `calculate` | Safe maths (no `eval`!): `sqrt(144) * 2` |
| 🔧 Tool | `current_time` | Current time in any timezone (default `Asia/Kolkata`) |
| 📄 Resource | `tasks://all` | All tasks as JSON |
| 📄 Resource | `tasks://stats` | Total, done, pending, high-priority and overdue counts |
| 📄 Resource | `tasks://{task_id}` | One task (a resource *template*) |
| 💬 Prompt | `plan_my_day` | Builds a time-blocked plan from your pending tasks |
| 💬 Prompt | `weekly_review` | A short weekly review from your stats |

Tasks are stored in SQLite at `~/.task_mcp/tasks.db`. You can change the path with the `TASK_MCP_DB` environment variable.

## 🏗️ How it works

```
┌──────────────────┐   JSON-RPC over stdio   ┌──────────────────────┐      ┌──────────┐
│ Host (Claude      │ ──────────────────────▶ │  task-mcp server     │ ───▶ │  SQLite  │
│ Desktop / VS Code)│ ◀────────────────────── │  tools · resources · │      │ tasks.db │
│  └─ MCP client    │                          │  prompts             │      └──────────┘
└──────────────────┘                          └──────────────────────┘
```

## 📁 Project structure

```
mcp-task-server/
├── src/task_mcp/
│   ├── server.py      # the MCP server: tools, resources, prompts
│   ├── db.py          # SQLite storage layer
│   ├── calc.py        # safe calculator (AST-based, no eval)
│   └── __main__.py    # lets you run: python -m task_mcp
├── tests/             # pytest: unit tests + end-to-end MCP client tests
├── examples/client_demo.py   # a Python MCP client that talks to the server over stdio
├── claude_desktop_config.example.json
└── pyproject.toml
```

## 🚀 Quick start

You need **Python 3.10 or newer**.

### Option A: with `uv` (recommended)

```bash
git clone https://github.com/<your-username>/mcp-task-server.git
cd mcp-task-server
uv sync --extra dev
uv run pytest                 # 20 tests should pass
uv run task-mcp               # starts the server on stdio (waits for a client)
```

### Option B: with `pip`

```bash
git clone https://github.com/<your-username>/mcp-task-server.git
cd mcp-task-server
python -m venv .venv
# Windows: .venv\Scripts\activate     macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"
pytest
python -m task_mcp
```

> When you run the server directly, it looks frozen. That's expected: it is waiting for an MCP client to talk to it over stdin and stdout. Press `Ctrl+C` to stop it.

## 🔍 Test it with the MCP Inspector

```bash
npx @modelcontextprotocol/inspector uv run task-mcp
```

This opens a browser UI (needs Node.js) where you can list and call every tool, read resources and try prompts.
Using pip? Run `npx @modelcontextprotocol/inspector python -m task_mcp` from your activated virtual environment.

Or run the included Python client, which talks to the server exactly the way Claude Desktop does:

```bash
python examples/client_demo.py
```

## 🤖 Connect it to Claude Desktop

Open **Claude Desktop → Settings → Developer → Edit Config** and add the server
(see `claude_desktop_config.example.json`):

```json
{
  "mcpServers": {
    "task-manager": {
      "command": "uv",
      "args": ["--directory", "C:\\Users\\YOU\\mcp-task-server", "run", "task-mcp"]
    }
  }
}
```

Using pip instead of uv? Point `command` at the Python inside your virtual environment:

```json
{
  "mcpServers": {
    "task-manager": {
      "command": "C:\\Users\\YOU\\mcp-task-server\\.venv\\Scripts\\python.exe",
      "args": ["-m", "task_mcp"]
    }
  }
}
```

Restart Claude Desktop **fully** (quit it from the system tray), then try:

- *"Add a high priority task to record my MCP video, due Friday."*
- *"What's pending? Sort it for me."*
- *"Use the plan_my_day prompt. I have 4 hours."*

### VS Code / Cursor

Create `.vscode/mcp.json` in any project:

```json
{
  "servers": {
    "task-manager": { "command": "uv", "args": ["--directory", "/path/to/mcp-task-server", "run", "task-mcp"] }
  }
}
```

## 🌐 Run over HTTP instead of stdio

```bash
uv run task-mcp --transport http --port 8000
# MCP endpoint: http://127.0.0.1:8000/mcp
```

## 🧠 Lessons in this code

1. **Docstrings and type hints become the tool schema.** The AI reads them to decide when and how to call your tool, so write them for the AI.
2. **Never `print()` in a stdio server.** stdout carries the protocol. Log to stderr.
3. **Return friendly error strings.** The model can read `"Error: ..."` and correct itself.
4. **Never `eval()` LLM input.** See `calc.py` for a safe AST-based approach.
5. **Keep storage separate** (`db.py`) so it's easy to test and swap.

## 🛠️ Ideas to extend it

- Add a `update_task` tool (rename or change priority)
- Swap SQLite for Notion, Google Tasks or Todoist
- Add tags and a `tasks://tag/{name}` resource template
- Deploy the HTTP version and add authentication

## 🧯 Troubleshooting

| Problem | Fix |
|---|---|
| `No module named 'mcp.server.fastmcp'` | You have SDK v2. Use `from mcp.server.mcpserver import MCPServer`, or pin `mcp<2` for old code. |
| Server not showing in Claude | Use **absolute** paths in the config, then fully quit and reopen Claude. Check the logs in Settings → Developer. |
| `spawn uv ENOENT` | Claude can't find `uv`. Use the full path to `uv.exe` (run `where uv` on Windows or `which uv` on macOS/Linux). |
| Timezone error on Windows | `pip install tzdata` (already included in the dependencies). |

## 📜 License

MIT. Use it, fork it, build on it. If it helped you, ⭐ the repo and subscribe to **Dhinesh Tech Lab**.
