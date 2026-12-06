"""Talk to the Task Manager server exactly like Claude Desktop does: over stdio.

Run:  python examples/client_demo.py
"""

import asyncio
import os
import sys
import tempfile

from mcp import Client, StdioServerParameters


async def main() -> None:
    # Use a throw-away database so the demo never touches your real tasks.
    env = {**os.environ, "TASK_MCP_DB": os.path.join(tempfile.mkdtemp(), "demo.db")}
    params = StdioServerParameters(command=sys.executable, args=["-m", "task_mcp"], env=env)

    async with Client(params) as client:
        tools = await client.list_tools()
        print("🔧 Tools:", ", ".join(t.name for t in tools.tools))

        for title, priority in [("Record MCP tutorial", "high"), ("Design thumbnail", "medium"), ("Reply to comments", "low")]:
            result = await client.call_tool("add_task", {"title": title, "priority": priority})
            print("➕", result.content[0].text)

        await client.call_tool("complete_task", {"task_id": 2})
        result = await client.call_tool("list_tasks", {"status": "all"})
        print("\n📋 All tasks:\n" + result.content[0].text)

        stats = await client.read_resource("tasks://stats")
        print("\n📊 Stats resource:", stats.contents[0].text)

        result = await client.call_tool("calculate", {"expression": "4000 / 30"})
        print("\n🧮", result.content[0].text, "watch hours per day needed 😅")


if __name__ == "__main__":
    asyncio.run(main())
