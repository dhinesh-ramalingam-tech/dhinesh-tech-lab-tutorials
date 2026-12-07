"""End-to-end tests: talk to the server over MCP with the SDK's in-memory Client.

This is the automated version of what you click through in MCP Inspector.
"""

import pytest
from mcp import Client

from server import mcp

pytestmark = pytest.mark.anyio


@pytest.fixture
def anyio_backend():
    return "asyncio"


async def test_lists_everything():
    async with Client(mcp) as client:
        tools = {t.name for t in (await client.list_tools()).tools}
        assert {
            "calculate_gst",
            "calculate_emi",
            "loan_schedule",
            "sip_calculator",
            "split_bill",
            "rupees_in_words",
        } <= tools

        prompts = {p.name for p in (await client.list_prompts()).prompts}
        assert {"explain_loan", "gst_invoice_check"} <= prompts

        resources = {str(r.uri) for r in (await client.list_resources()).resources}
        assert "gst://slabs" in resources


async def test_call_gst_tool_structured_output():
    async with Client(mcp) as client:
        result = await client.call_tool("calculate_gst", {"amount": 1000, "rate": 18})
        assert not result.is_error
        assert result.structured_content["total_price"] == 1180


async def test_tool_error_is_reported_not_crashed():
    async with Client(mcp) as client:
        result = await client.call_tool("split_bill", {"total": 500, "people": 0})
        assert result.is_error
        # ToolError passes our message through to the client (and the AI)
        assert "people must be at least 1" in result.content[0].text


async def test_progress_tool():
    updates = []

    async def on_progress(progress, total, message):
        updates.append((progress, total))

    async with Client(mcp) as client:
        result = await client.call_tool(
            "loan_schedule",
            {"principal": 500000, "annual_rate": 9, "years": 3},
            progress_callback=on_progress,
        )
        assert not result.is_error
        assert "Balance left" in result.content[0].text
        assert updates[-1] == (3, 3)


async def test_read_resource_template():
    async with Client(mcp) as client:
        result = await client.read_resource("inr://format/1234567")
        assert "₹12,34,567.00" in result.contents[0].text
