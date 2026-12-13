"""Test 1: the 'glue' work of ONE agent step in Python.
Parse the model's tool call (JSON) -> validate -> run the tool -> serialize the result."""
import json, time, sys, platform
from pydantic import BaseModel

class GstArgs(BaseModel):
    amount: float
    rate: float = 18

class GstResult(BaseModel):
    base_price: float
    cgst: float
    sgst: float
    total_price: float

def calculate_gst(a: GstArgs) -> GstResult:
    gst = a.amount * a.rate / 100
    return GstResult(base_price=a.amount, cgst=gst / 2, sgst=gst / 2, total_price=a.amount + gst)

TOOL_CALL = '{"name": "calculate_gst", "arguments": {"amount": 1000, "rate": 18}}'
TOOLS = {"calculate_gst": (GstArgs, calculate_gst)}

def step(raw: str) -> str:
    call = json.loads(raw)
    Args, fn = TOOLS[call["name"]]
    return fn(Args.model_validate(call["arguments"])).model_dump_json()

N = 200_000
for _ in range(5000): step(TOOL_CALL)          # warm-up
t = time.perf_counter()
for _ in range(N): out = step(TOOL_CALL)
us = (time.perf_counter() - t) / N * 1e6
print(f"python {platform.python_version()} | one agent step (parse+validate+tool+serialize): {us:.2f} µs")
print("result:", out)
