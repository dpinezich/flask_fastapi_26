# Flask & FastAPI — Modern Python APIs

Course material for the two-day course: 8 chapters of 90 minutes, each with slides,
examples to follow along, an exercise and a sample solution.

## Getting started

1. **Setup:** work through `0-material/setup.pdf` (or `setup.md`) step by step, about 30–45 min.
   Afterwards a `.venv` with all packages from `requirements.txt` lives in the course folder.
   `python 0-material/check_setup.py` checks it.
2. **Smoke test:** `0-material/starter/README.md`. If Flask and FastAPI answer locally, you are ready.
3. **Slides:** in every chapter under `01-slides/` as a PDF, all of them together in
   `Flask_FastAPI_complete.pdf`.

## Structure

| Folder | Contents |
|---|---|
| `0-material/` | Setup guide, starter for the smoke test |
| `N-…/01-slides/` | Slides as PDF (and the Markdown source) |
| `N-…/02-examples/` | Examples from the course, each with its own `README.md` (start command, port) |
| `N-…/03-exercises/` | Exercise `chNN_exercise.md`, some with a `starter/` to build on |
| `N-…/04-solutions/` | Sample solution for the exercise |

| Ch. | Topic | Day |
|---|---|---|
| 1 | Flask vs. FastAPI: overview & comparison | 1 |
| 2 | Architecture of modern, scalable APIs | 1 |
| 3 | Async & performance | 1 |
| 4 | Practical REST API development | 1 |
| 5 | Validation, serialisation & docs | 2 |
| 6 | Testability & extensibility | 2 |
| 7 | Benchmarking & scaling | 2 |
| 8 | Production best practices | 2 |

## Tips

- **One venv for everything:** the `.venv` in the course folder. Every new terminal: change into the
  course folder, `source .venv/bin/activate` (Windows/Git Bash: `source .venv/Scripts/activate`).
- **Paths in the READMEs** start from the course folder, e.g. `cd 4-practical-development-REST/02-examples/fastapi_todos`.
  Then run the start command from the README.
- To run an example's tests: call `pytest` inside its folder.
- **Ports:** chapter N uses 5(N−1)xx (chapter 1 → 50xx, chapter 4 → 53xx, chapter 8 → 57xx), the starter
  5001 and 8000, so several examples can run at once. Always use `127.0.0.1` with `curl`.
- `requirements-lock.txt` contains the exact tested versions, in case `requirements.txt` ever pulls in
  a newer, incompatible version.
- The name of the course folder shows which version you have (`flask-fastapi-en-<version>/`).
