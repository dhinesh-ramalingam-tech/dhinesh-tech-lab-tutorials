"""Test 3: CPU-bound work on 2 threads. GIL build vs free-threaded build."""
import sys, sysconfig, threading, time, platform

def count_primes(lo, hi):
    n = 0
    for k in range(max(lo, 2), hi):
        d = 2
        while d * d <= k:
            if k % d == 0: break
            d += 1
        else:
            n += 1
    return n

LIMIT = 300_000
t = time.perf_counter(); r1 = count_primes(0, LIMIT); one = time.perf_counter() - t
res = [0, 0]
def w(i, lo, hi): res[i] = count_primes(lo, hi)
# split the same work into 2 threads (1 thread per core on this machine)
ts = [threading.Thread(target=w, args=(0, 0, 200_000)), threading.Thread(target=w, args=(1, 200_000, LIMIT))]
t = time.perf_counter(); [x.start() for x in ts]; [x.join() for x in ts]; two = time.perf_counter() - t
ft = bool(sysconfig.get_config_var("Py_GIL_DISABLED"))
gil = sys._is_gil_enabled() if hasattr(sys, "_is_gil_enabled") else True
print(f"python {platform.python_version()} free-threaded-build={ft} GIL-enabled={gil}")
print(f"primes below {LIMIT:,}: {r1} (threads: {sum(res)})")
print(f"1 thread: {one:.2f} s | 2 threads: {two:.2f} s | speed-up: {one/two:.2f}x")
