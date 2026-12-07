"""India Money Tools - a beginner-friendly MCP server built to explore MCP Inspector.

Run it inside MCP Inspector:
    uv run mcp dev server.py

Or run it on its own:
    uv run server.py                      # stdio (for Claude Desktop, Inspector, etc.)
    uv run server.py --http               # Streamable HTTP at http://127.0.0.1:8000/mcp
"""

from __future__ import annotations

import json
import logging
import sys

from mcp.server.mcpserver import Context, MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import BaseModel, Field

import india_money as im

# stdio servers must never print to stdout (that is the protocol channel).
# Log to stderr instead: MCP Inspector shows it in the Console tab.
logging.basicConfig(stream=sys.stderr, level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("india-money")


def checked(fn, *args):
    """Run a calculation and turn bad input into a ToolError.

    In MCP SDK v2 a plain exception is hidden from the client (it only sees
    "Error executing tool ..."). ToolError passes our message through, so the
    AI can read it and fix its own call. Try split_bill with people=0 in Inspector.
    """
    try:
        return fn(*args)
    except ValueError as exc:
        raise ToolError(str(exc)) from exc


mcp = MCPServer(
    "India Money Tools",
    instructions=(
        "Indian money helpers: GST, EMI, SIP, bill splitting and rupee formatting. "
        "Amounts are in Indian Rupees (INR). Results are estimates, not financial advice."
    ),
    version="1.0.0",
)


# ------------------------------------------------------------------ output models
# Pydantic models give each tool an output schema, which Inspector shows you.
class GstResult(BaseModel):
    rate_percent: float
    base_price: float = Field(description="Price before GST")
    gst_amount: float
    cgst: float = Field(description="Central GST (intra-state only)")
    sgst: float = Field(description="State GST (intra-state only)")
    igst: float = Field(description="Integrated GST (inter-state only)")
    total_price: float


class EmiResult(BaseModel):
    emi: float = Field(description="Monthly instalment in INR")
    months: int
    total_payment: float
    total_interest: float


class SipResult(BaseModel):
    invested: float
    estimated_value: float
    estimated_gain: float


class SplitResult(BaseModel):
    grand_total: float
    per_person: float
    first_person_pays: float = Field(description="Includes any leftover paise")


# ------------------------------------------------------------------ tools
@mcp.tool()
def calculate_gst(amount: float, rate: float = 18, inclusive: bool = False, interstate: bool = False) -> GstResult:
    """Calculate GST on an amount in INR.

    Args:
        amount: The price in rupees.
        rate: GST rate in percent. Main slabs: 0, 5, 18, 40.
        inclusive: True if `amount` already includes GST.
        interstate: True for inter-state sale (IGST); False splits into CGST + SGST.
    """
    return GstResult(**checked(im.gst_breakdown, amount, rate, inclusive, interstate))


@mcp.tool()
def calculate_emi(principal: float, annual_rate: float, years: float) -> EmiResult:
    """Monthly EMI for a loan (home, car, personal).

    Args:
        principal: Loan amount in rupees.
        annual_rate: Yearly interest rate in percent, e.g. 8.5.
        years: Loan tenure in years, e.g. 20 or 1.5.
    """
    months = round(years * 12)
    return EmiResult(**checked(im.emi, principal, annual_rate, months))


@mcp.tool()
async def loan_schedule(principal: float, annual_rate: float, years: int, ctx: Context) -> str:
    """Year-by-year loan summary. Sends progress notifications and writes logs to
    stderr, so watch the Protocol and Console tabs in Inspector while it runs."""
    months = years * 12
    log.info("Building schedule for %s over %d months", im.format_inr(principal), months)
    rows = checked(im.amortization, principal, annual_rate, months)

    lines = ["Year | Interest paid | Principal paid | Balance left"]
    for year in range(1, years + 1):
        chunk = rows[(year - 1) * 12 : year * 12]
        interest = sum(r["interest"] for r in chunk)
        principal_paid = sum(r["principal"] for r in chunk)
        balance = chunk[-1]["balance"]
        lines.append(
            f"{year:>4} | {im.format_inr(interest):>14} | {im.format_inr(principal_paid):>14} | {im.format_inr(balance)}"
        )
        await ctx.report_progress(year, years, message=f"Year {year} of {years}")

    log.info("Schedule ready")
    return "\n".join(lines)


@mcp.tool()
def sip_calculator(monthly_investment: float, expected_annual_return: float, years: int) -> SipResult:
    """Estimate the future value of a monthly SIP (mutual fund systematic investment plan).
    Returns are not guaranteed; this is a projection only."""
    return SipResult(**checked(im.sip_future_value, monthly_investment, expected_annual_return, years))


@mcp.tool()
def split_bill(total: float, people: int, tip_percent: float = 0) -> SplitResult:
    """Split a restaurant bill equally between friends.

    Try people = 0 in Inspector to see how a tool error looks.
    """
    log.info("split_bill called with total=%s people=%s", total, people)
    return SplitResult(**checked(im.split_bill, total, people, tip_percent))


@mcp.tool()
def rupees_in_words(amount: float) -> str:
    """Write an amount the way it goes on a cheque, using lakh and crore."""
    return f"{im.format_inr(amount)}\n{checked(im.amount_in_words, amount)}"


# ------------------------------------------------------------------ resources
@mcp.resource("gst://slabs", mime_type="application/json")
def gst_slabs() -> str:
    """Main GST slabs in India after GST 2.0 (effective 22 Sep 2025)."""
    return json.dumps(im.GST_SLABS, indent=2)


@mcp.resource("inr://format/{amount}")
def inr_format(amount: str) -> str:
    """Resource template: format any number in Indian style, e.g. inr://format/1234567."""
    value = float(amount)
    return f"{im.format_inr(value)} ({im.amount_in_words(value)})"


# ------------------------------------------------------------------ prompts
@mcp.prompt()
def explain_loan(principal: str, annual_rate: str, years: str) -> str:
    """Ask the AI to explain a loan in simple Hinglish-friendly English."""
    return (
        f"I am taking a loan of ₹{principal} at {annual_rate}% per year for {years} years. "
        "Use the calculate_emi and loan_schedule tools, then explain in simple English: "
        "my EMI, total interest, and two practical tips to save interest (like part-prepayment)."
    )


@mcp.prompt()
def gst_invoice_check(item: str, price: str) -> str:
    """Ask the AI to check the GST on a shop bill."""
    return (
        f"I bought '{item}' for ₹{price}. Which GST slab most likely applies? "
        "Use calculate_gst with inclusive=true to show the base price, CGST and SGST."
    )


def main() -> None:
    if "--http" in sys.argv:
        mcp.run(transport="streamable-http", port=8000)
    else:
        mcp.run()


if __name__ == "__main__":
    main()
