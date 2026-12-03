"""Two clients at once: measures how long each one waits for its response.

The same as `curl … & curl …; wait`, but without `&`. For PowerShell and cmd, or if the
curl line does not work. Delay server (5290) and demo (5200) must be running.

Usage (in the folder of this file):
    python two_clients.py bad-async
    python two_clients.py blocking
"""
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import httpx

BASE = "http://127.0.0.1:5200"


def call(path: str, start_delay: float) -> str:
    """Sends one request and returns the response plus the client's waiting time."""
    time.sleep(start_delay)  # client 2 starts 0.1 s later so the order is fixed
    t0 = time.perf_counter()
    response = httpx.get(f"{BASE}/{path}", timeout=30)
    return f"{response.text}  {time.perf_counter() - t0:.2f} s"


def main() -> None:
    path = sys.argv[1] if len(sys.argv) > 1 else "bad-async"
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(call, [path, path], [0.0, 0.1]))
    for number, line in enumerate(results, start=1):
        print(f"Client {number}: {line}")


if __name__ == "__main__":
    main()
