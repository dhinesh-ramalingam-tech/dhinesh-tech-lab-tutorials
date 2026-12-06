"""Task Manager MCP Server.

Exposes all three MCP building blocks:
  * Tools     -> actions the AI can perform (add_task, complete_task, ...)
  * Resources -> read-only data the AI can load (tasks://all, tasks://stats)
  * Prompts   -> reusable prompt templates (plan_my_day, weekly_review)

Run it:
    task-mcp                     # stdio (for Claude Desktop, VS Code, Cursor...)
    task-mcp --transport http    # Streamable HTTP on http://127.0.0.1:8000/mcp
    npx @modelcontextprotocol/inspector uv run task-mcp   # open the MCP Inspector
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from datetime import datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from mcp.server.mcpserver import MCPServer

from task_mcp.calc import safe_eval
from task_mcp.db import TaskStore

# IMPORTANT: with the stdio transport, stdout carries the JSON-RPC messages.
# Never print() to stdout - log to stderr instead, or you will corrupt the protocol.
logging.basicConfig(level=logging.INFO, stream=sys.stderr, format="%(levelname)s %(message)s")
log = logging.getLogger("task-mcp")

mcp = MCPServer(
    name="task-manager",
    instructions="A personal task manager. Use the tools to add, list, complete and delete tasks.",
)
store = TaskStore()


# ═══════════════════════════ TOOLS ═══════════════════════════
@mcp.tool()
def add_task(title: str, priority: str = "medium", due_date: str | None = None) -> str:
    """Add a new task.

    Args:
        title: What needs to be done.
        priority: One of "low", "medium" or "high".
        due_date: Optional due date in YYYY-MM-DD format.
    """
    try:
        task = store.add(title, priority, due_date)
    except ValueError as exc:
        return f"Error: {exc}"
    log.info("Added task %s", task.id)
    return f"Added task: {task.pretty()}"


@mcp.tool()
def list_tasks(status: str = "pending") -> str:
    """List tasks, sorted by priority and due date.

    Args:
        status: "pending", "done" or "all".
    """
    try:
        tasks = store.list(status)
    except ValueError as exc:
        return f"Error: {exc}"
    if not tasks:
        return f"No {status} tasks."
    return "\n".join(t.pretty() for t in tasks)


@mcp.tool()
def complete_task(task_id: int) -> str:
    """Mark a task as done using its numeric id."""
    task = store.complete(task_id)
    return f"Completed: {task.pretty()}" if task else f"Error: no task with id {task_id}."


@mcp.tool()
def delete_task(task_id: int) -> str:
    """Delete a task permanently using its numeric id."""
    return f"Deleted task #{task_id}." if store.delete(task_id) else f"Error: no task with id {task_id}."


@mcp.tool()
def search_tasks(query: str) -> str:
    """Find tasks whose title contains the given text."""
    tasks = store.search(query)
    return "\n".join(t.pretty() for t in tasks) if tasks else f"No tasks match '{query}'."


@mcp.tool()
def calculate(expression: str) -> str:
    """Safely evaluate a maths expression, e.g. "(25 * 4) / 3" or "sqrt(144)"."""
    try:
        return f"{expression} = {safe_eval(expression)}"
    except (ValueError, SyntaxError, ZeroDivisionError, TypeError) as exc:
        return f"Error: {exc}"


@mcp.tool()
def current_time(timezone: str = "Asia/Kolkata") -> str:
    """Get the current date and time in an IANA timezone like "Asia/Kolkata" or "America/New_York"."""
    try:
        now = datetime.now(ZoneInfo(timezone))
    except (ZoneInfoNotFoundError, ValueError):
        return f"Error: unknown timezone '{timezone}'."
    return now.strftime(f"%A, %d %B %Y, %I:%M %p ({timezone})")


# ═════════════════════════ RESOURCES ═════════════════════════
@mcp.resource("tasks://all", mime_type="application/json")
def all_tasks() -> str:
    """Every task in the database as JSON."""
    return json.dumps([t.to_dict() for t in store.list("all")], indent=2)


@mcp.resource("tasks://stats", mime_type="application/json")
def task_stats() -> str:
    """Counts of total, done, pending, high-priority and overdue tasks."""
    return json.dumps(store.stats(), indent=2)


@mcp.resource("tasks://{task_id}", mime_type="application/json")
def task_by_id(task_id: int) -> str:
    """A single task by id (a resource *template*)."""
    task = store.get(int(task_id))
    return json.dumps(task.to_dict() if task else {"error": "not found"}, indent=2)


# ══════════════════════════ PROMPTS ══════════════════════════
@mcp.prompt()
def plan_my_day(hours_available: int = 8) -> str:
    """Create a realistic plan for today from pending tasks."""
    pending = "\n".join(t.pretty() for t in store.list("pending")) or "(no pending tasks)"
    return (
        f"I have {hours_available} hours today. Here are my pending tasks:\n{pending}\n\n"
        "Make a time-blocked schedule. Do high-priority and overdue tasks first, "
        "add short breaks, and tell me which tasks to postpone."
    )


@mcp.prompt()
def weekly_review() -> str:
    """Review progress and suggest improvements."""
    return (
        "Here are my task statistics:\n"
        f"{json.dumps(store.stats(), indent=2)}\n\n"
        "Give me a short weekly review: what went well, what is slipping, "
        "and three concrete suggestions for next week."
    )


# ═══════════════════════════ ENTRY ═══════════════════════════
def main() -> None:
    parser = argparse.ArgumentParser(description="Task Manager MCP server")
    parser.add_argument("--transport", choices=["stdio", "http"], default="stdio")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()

    if args.transport == "http":
        log.info("Serving Streamable HTTP on http://127.0.0.1:%s/mcp", args.port)
        mcp.run(transport="streamable-http", port=args.port)
    else:
        log.info("Serving over stdio")
        mcp.run()


if __name__ == "__main__":
    main()
