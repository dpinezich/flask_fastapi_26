"""Task 4 — sample solution.

Add these two endpoints to app/main.py (inside create_app).
"""
from itertools import count

from fastapi import Depends, FastAPI, HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session


def register_health_endpoints(app: FastAPI, get_db):
    """Liveness is cheap; readiness checks the dependencies."""

    @app.get("/livez")
    async def livez():
        return {"ok": True}

    @app.get("/readyz")
    def readyz(db: Session = Depends(get_db)):
        try:
            db.execute(text("SELECT 1"))
        except Exception as e:
            raise HTTPException(503, f"db unavailable: {e}") from e
        return {"ok": True}


# --- Offline variant without a DB ----------------------------------------
# The counter lives in the process's memory: with `uvicorn --workers 4` every
# worker has its own counter, so the 503 comes on every 10th call per worker.
_counter = count()


def register_fake_readiness(app: FastAPI):
    """Every 10th request returns 503, simulating a flaky dependency."""

    @app.get("/readyz")
    async def readyz():
        n = next(_counter)
        if n and n % 10 == 0:
            raise HTTPException(503, "dependency flaky")
        return {"ok": True}
