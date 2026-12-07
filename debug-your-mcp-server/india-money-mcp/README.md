# 🇮🇳 India Money Tools: an MCP server to learn MCP Inspector

A small, beginner-friendly **Model Context Protocol (MCP)** server in Python.
It gives an AI assistant real Indian money tools (GST, EMI, SIP, bill splitting, rupees in lakh and crore),
and it was built to **test and debug with MCP Inspector**.

> 🎥 Built in the video **"MCP Inspector Explained: Test & Debug Your MCP Server"** on
> **[Dhinesh Tech Lab](https://www.youtube.com/@DhineshTechLab)**: *Let's learn by building.*
> <!-- Replace the link above with your real channel and video URL -->

---

## What's inside

| MCP feature | Name | What it does |
|---|---|---|
| 🛠 Tool | `calculate_gst` | Adds or extracts GST and splits it into CGST + SGST, or IGST |
| 🛠 Tool | `calculate_emi` | Monthly EMI, total interest for any loan |
| 🛠 Tool | `loan_schedule` | Year-by-year loan table, **sends progress notifications** and stderr logs |
| 🛠 Tool | `sip_calculator` | Future value of a monthly SIP |
| 🛠 Tool | `split_bill` | Splits a bill between friends (pass `people = 0` to see a tool error) |
| 🛠 Tool | `rupees_in_words` | `₹12,34,567.00` → "Rupees Twelve Lakh Thirty Four Thousand…" |
| 📄 Resource | `gst://slabs` | Main GST slabs after GST 2.0 (0 / 5 / 18 / 40 %) as JSON |
| 📄 Resource template | `inr://format/{amount}` | Formats any number in Indian style |
| 💬 Prompt | `explain_loan` | Ready-made prompt that asks the AI to explain a loan |
| 💬 Prompt | `gst_invoice_check` | Ready-made prompt to check GST on a shop bill |

Tools return **Pydantic models**, so every tool has an output schema and returns structured content.
You can see both in Inspector.

```
india-money-mcp/
├── server.py              # the MCP server (tools, resources, prompts)
├── india_money.py         # plain-Python calculations (no MCP code)
├── tests/
│   ├── test_india_money.py   # unit tests for the maths
│   └── test_server.py        # end-to-end tests through an in-memory MCP client
├── pyproject.toml
└── .github/workflows/ci.yml  # runs lint + tests on every push
```

---

## Prerequisites

- **Python 3.11+**
- **[uv](https://docs.astral.sh/uv/)**, the fast Python package manager
  (Windows: `powershell -c "irm https://astral.sh/uv/install.ps1 | iex"`)
- **Node.js 22.19 or newer**, because MCP Inspector runs through `npx`

## Quick start

```bash
git clone https://github.com/<your-username>/india-money-mcp.git
cd india-money-mcp
uv sync
```

### Open it in MCP Inspector (one command)

```bash
uv run mcp dev server.py
```

Inspector prints a URL with a **session token** in it and opens your browser. Use that URL;
the token protects the local backend, which can start processes on your machine.

<details>
<summary>Prefer to launch Inspector yourself?</summary>

```bash
npx @modelcontextprotocol/inspector uv run server.py
```
</details>

---

## Things to try in Inspector

1. **Tools tab** → `calculate_gst` → `amount = 1180`, `rate = 18`, `inclusive = true` → **Run**.
   You get base price ₹1000 and ₹90 each of CGST and SGST, as structured JSON.
2. **Tools tab** → `split_bill` → `total = 500`, `people = 0`.
   This deliberately fails. See how Inspector shows a **tool error** (`isError: true`) with the message
   `people must be at least 1` instead of crashing. In SDK v2 only a `ToolError` passes its message
   through. A plain exception is hidden, and the client only sees `Error executing tool split_bill`.
3. **Tools tab** → `loan_schedule` → `principal = 2500000`, `annual_rate = 8.5`, `years = 5`.
   Open the **Protocol** tab to watch the `notifications/progress` messages arrive,
   and the **Console** tab to see the server's stderr logs.
4. **Resources tab** → read `gst://slabs`, then try the template `inr://format/{amount}` with `123456789`.
5. **Prompts tab** → `explain_loan` → fill the arguments and preview the generated message.
6. **Protocol tab** → expand any entry to see the raw JSON-RPC request and response.

> 💡 Pin the monitor group to keep **Protocol** / **Console** open in a sidebar while you test tools.

## Inspector CLI mode (great for scripts and CI)

```bash
# List every tool
npx @modelcontextprotocol/inspector --cli uv run server.py --method tools/list

# Call a tool
npx @modelcontextprotocol/inspector --cli uv run server.py \
  --method tools/call --tool-name calculate_emi \
  --tool-arg principal=1000000 --tool-arg annual_rate=10 --tool-arg years=10
```

There is also a terminal UI: `npx @modelcontextprotocol/inspector --tui uv run server.py`

## Run over Streamable HTTP

```bash
uv run server.py --http          # serves http://127.0.0.1:8000/mcp
npx @modelcontextprotocol/inspector --server-url http://127.0.0.1:8000/mcp --transport http
```

## Use it from Claude Desktop

```json
{
  "mcpServers": {
    "india-money": {
      "command": "uv",
      "args": ["--directory", "C:/path/to/india-money-mcp", "run", "server.py"]
    }
  }
}
```

Or simply run `uv run mcp install server.py`.

## Run the tests

```bash
uv run pytest -v
uv run ruff check .
```

`tests/test_server.py` uses the SDK's in-memory `Client`, which is the automated version of
what you click through in Inspector.

---

## Common Inspector problems

| Symptom | Fix |
|---|---|
| `npx` not found | Install Node.js 22.19+ and restart the terminal |
| Connection error right away | Run `uv run server.py` alone first. A Python error will show up there |
| Garbled or invalid JSON | Something printed to **stdout**. In stdio servers, log to **stderr** only |
| "Unauthorized" in the browser | Open the exact URL Inspector printed (it carries the token) |
| Tool not listed | Check the `@mcp.tool()` decorator, then reconnect. Tools load at connect time |

## Disclaimer

Calculations are for learning and estimation only, not financial or tax advice.
GST slabs reflect the GST 2.0 structure effective 22 Sep 2025. Always check current rates for your item's HSN/SAC code.

## License

MIT. Use it, fork it, build on it. If it helped you, ⭐ the repo and subscribe to **Dhinesh Tech Lab**.
