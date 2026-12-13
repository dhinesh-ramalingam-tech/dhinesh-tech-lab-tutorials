"""Test 5: three 1-second waits (stand-ins for model/tool calls), one by one vs concurrently."""
import asyncio, time

async def call(name: str) -> str:
    await asyncio.sleep(1)  # pretend network wait
    return name

async def main():
    t = time.perf_counter()
    for n in ("llm", "search", "db"):
        await call(n)
    seq = time.perf_counter() - t
    t = time.perf_counter()
    await asyncio.gather(call("llm"), call("search"), call("db"))
    con = time.perf_counter() - t
    print(f"one by one: {seq:.2f} s | concurrently (asyncio.gather): {con:.2f} s")

asyncio.run(main())
