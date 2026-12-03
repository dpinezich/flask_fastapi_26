# Setup Smoke Test: Starter

These two tiny apps check **before the course starts** whether your environment is
ready: Python, virtual environment, dependencies, Flask, FastAPI, Uvicorn, Pydantic.

> **If both endpoints respond, you are ready for day 1.**

---

## Prerequisites

Python 3.11+ and the course venv from [`setup.md`](../setup.md), section 1.2: created in the
course folder `flask-fastapi-en-<version>/`, `pip install -r requirements.txt` done, venv active
(`(.venv)` before the prompt). All commands below start in the course folder.

## Test 1: Flask

In **one terminal**:

```bash
cd 0-material/starter/hello_flask
python app.py
```

In **a second terminal**:

```bash
curl -s http://127.0.0.1:5001/ | python -m json.tool
```

**Expected response** (versions may differ; Flask sorts the keys alphabetically):

```json
{
    "framework": "flask",
    "message": "Hello from the Flask starter, your setup works.",
    "python": "3.13.5",
    "version": "3.1.3"
}
```

→ Press `Ctrl+C` to stop the server.

## Test 2: FastAPI

In a **third terminal** in the course folder (Flask may keep running, the ports differ):

```bash
cd 0-material/starter/hello_fastapi
uvicorn app:app --port 8000
```

In **a second terminal**:

```bash
curl -s http://127.0.0.1:8000/ | python -m json.tool
```

**Expected response**:

```json
{
    "framework": "fastapi",
    "version": "0.165.0",
    "pydantic": "2.14.4",
    "python": "3.13.5",
    "message": "Hello from the FastAPI starter, your setup works."
}
```

**Bonus**: open the Swagger UI at <http://127.0.0.1:8000/docs>

→ Press `Ctrl+C` to stop the server.

---

## Both apps at the same time

The ports are deliberately different (Flask: 5001, FastAPI: 8000), so
you can run both servers side by side in two terminals.

## If you run into problems

| Symptom | Cause | Fix |
|---------|---------|-----|
| `ModuleNotFoundError: No module named 'flask'` | venv not activated | in the course folder: `source .venv/bin/activate` |
| `ModuleNotFoundError: No module named 'fastapi'` | requirements not installed | `pip install -r requirements.txt` |
| `Address already in use` | Port already taken (old server, Docker container) | stop the old server, check `docker ps`, or use a different port, e.g. `--port 8001` |
| `Address already in use` on port 5000 | On macOS, port 5000 is often taken by AirPlay Receiver | that's why the starter uses 5001; alternatively, disable AirPlay Receiver in System Settings |
| C build errors during `pip install` | no ready-made package for your Python version | recreate the venv with Python 3.13 |
| `command not found: uvicorn` | venv not activated or broken | recreate the venv, `pip install -r requirements.txt` |

`python 0-material/check_setup.py` gives more hints. If something doesn't work: bring the error output with you on the first day and
we'll fix it together during the setup phase.
