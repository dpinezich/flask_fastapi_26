"""Offset vs. keyset: response time as page depth grows.

Run (in the pagination/ folder):
    python measure.py              → table in the terminal
Result (rough, M-series Mac, 1 million rows): offset grows linearly with depth,
keyset stays flat. The offset value includes the COUNT(*) for meta.total.
"""
import os
import time

os.environ.setdefault("SEED_ROWS", "1000000")

import app as demo  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

DEPTHS = [0, 10_000, 100_000, 250_000, 500_000, 900_000]
REPEAT = 5


def cursor_at(client: TestClient, depth: int) -> str | None:
    """Build the cursor for position `depth` directly from the DB (instead of paging there)."""
    if depth == 0:
        return None
    with demo.SessionLocal() as db:
        todo = db.get(demo.Todo, depth)
        return demo.encode_cursor(todo)


def timed(client: TestClient, url: str, params: dict) -> float:
    best = float("inf")
    for _ in range(REPEAT):
        t0 = time.perf_counter()
        assert client.get(url, params=params).status_code == 200
        best = min(best, time.perf_counter() - t0)
    return best * 1000


def main() -> list[tuple[int, float, float]]:
    results = []
    with TestClient(demo.app) as client:
        print(f"{'Depth':>9} | {'Offset ms':>9} | {'Keyset ms':>9}")
        print("-" * 34)
        for depth in DEPTHS:
            off = timed(client, "/offset/todos", {"limit": 20, "offset": depth})
            params = {"limit": 20}
            if (c := cursor_at(client, depth)) is not None:
                params["cursor"] = c
            key = timed(client, "/cursor/todos", params)
            results.append((depth, off, key))
            print(f"{depth:>9,} | {off:>9.1f} | {key:>9.1f}")
    return results


if __name__ == "__main__":
    main()
