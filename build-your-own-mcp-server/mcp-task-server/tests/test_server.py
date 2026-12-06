"""End-to-end tests: a real MCP client talks to our server in-process."""

import json

import pytest
from mcp import Client

from task_mcp import server
from task_mcp.db import TaskStore

pytestmark = pytest.mark.anyio


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture(autouse=True)
def fresh_store(monkeypatch):
    monkeypatch.setattr(server, "store", TaskStore(":memory:"))


def text(result) -> str:
    return result.content[0].text


async def test_lists_all_tools():
    async with Client(server.mcp) as client:
        names = {t.name for t in (await client.list_tools()).tools}
    assert names == {
        "add_task", "list_tasks", "complete_task", "delete_task",
        "search_tasks", "calculate", "current_time",
    }


async def test_task_workflow():
    async with Client(server.mcp) as client:
        r = await client.call_tool("add_task", {"title": "Edit video", "priority": "high"})
        assert "#1" in text(r)
        await client.call_tool("complete_task", {"task_id": 1})
        r = await client.call_tool("list_tasks", {"status": "done"})
        assert "Edit video" in text(r)


async def test_errors_are_friendly():
    async with Client(server.mcp) as client:
        r = await client.call_tool("add_task", {"title": "x", "priority": "urgent"})
        assert text(r).startswith("Error:")
        r = await client.call_tool("calculate", {"expression": "1/0"})
        assert text(r).startswith("Error:")


async def test_resources_and_prompts():
    async with Client(server.mcp) as client:
        await client.call_tool("add_task", {"title": "Thumbnail", "due_date": "2000-01-01"})
        stats = await client.read_resource("tasks://stats")
        assert json.loads(stats.contents[0].text)["overdue"] == 1

        one = await client.read_resource("tasks://1")
        assert json.loads(one.contents[0].text)["title"] == "Thumbnail"

        prompt = await client.get_prompt("plan_my_day", {"hours_available": "4"})
        assert "4 hours" in prompt.messages[0].content.text
