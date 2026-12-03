# Setup Guide: Preparing for the Course

This guide helps you set up your development environment **before the course starts**.
Allow about 30–45 minutes and work through the steps in order.

> **Goal:** On the first morning you have a working Python 3.11+, know your editor
> and can start the example apps from the course folder straight away.

---

## 0. Unzip the course material

You get the course material as a ZIP file `flask-fastapi-en-<version>.zip`: slides as PDF
(and as Markdown source), examples, exercises and solutions. Unzip it to a place
**without spaces in the path** and work inside the folder `flask-fastapi-en-<version>/`. This is
the **course folder**: every command in the course starts there, and paths like
`4-…/02-examples/…` are relative to it. You don't need to set up Slidev.

---

## 1. Required: this has to work

### 1.1 Python 3.11+

The course uses modern language features (e.g. `datetime.now(timezone.utc)`,
the `Self` type, the `match` statement, strict Pydantic v2). **Python 3.11 or newer**
is required; all examples and tests are verified with 3.11 and 3.14, and the
versions in between work as well.

```bash
python3 --version   # should print >= 3.11
```

**Recommended: Python 3.13** (mature, ready-made packages for everything). Install it in isolation with a
version manager:

- **macOS / Linux:** [pyenv](https://github.com/pyenv/pyenv)
  ```bash
  pyenv install 3.13
  pyenv local 3.13
  ```
- **All platforms (modern, faster):** [uv](https://docs.astral.sh/uv/)
  ```bash
  uv python install 3.13
  ```
- **Windows:** the official Python from [python.org](https://www.python.org/downloads/)
  (tick "Add Python to PATH" in the installer).

### 1.2 Virtual environment + dependencies

There is **one** venv for the whole course, in the course folder. All examples, exercises
and solutions run with it; you never create another one.

```bash
cd flask-fastapi-en-<version>      # e.g. flask-fastapi-en-1.0.0
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python 0-material/check_setup.py # checks Python, venv, packages, ports, Docker
```

With `uv` (much faster):

```bash
uv venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
uv pip install -r requirements.txt
```

`requirements.txt` allows version ranges. If you want exactly the tested versions,
install `requirements-lock.txt` instead (same command, different file).

> **Every new terminal:** first change into the course folder and run `source .venv/bin/activate`.
> If `(.venv)` appears before the prompt, you are set.

### 1.3 Docker (from chapter 7)

In the last chapters we containerise a FastAPI app.
Install one of the two options:

- **Docker Desktop** (macOS / Windows / Linux): graphical option
- **Colima** (macOS, leaner) or **Podman** (Linux): CLI only

```bash
docker --version
docker run --rm hello-world      # smoke test
```

Optional, saves waiting on the course Wi-Fi: pull the two images from chapter 7 now.

```bash
docker pull python:3.12-slim
docker pull nginx:1.28-alpine
```

If it is missing: [Docker Desktop](https://www.docker.com/products/docker-desktop/)
(macOS / Windows / Linux), [Colima](https://github.com/abiosoft/colima) (macOS)
or [Podman](https://podman.io/) (Linux).

### 1.4 Git (from chapter 8)

```bash
git --version                    # should be >= 2.30
```

If it is missing: [git-scm.com/downloads](https://git-scm.com/downloads).
On Windows, Git comes with **Git Bash**, which you need for the course (next section).

### 1.5 Windows

The commands in the course are written for a Bash shell (macOS, Linux). On Windows:

- Use **Git Bash** (ships with Git for Windows) as your terminal. `curl`, `source`, `$(…)`,
  `{1..20}` and the JSON examples with `-d '…'` work there as shown.
  In Git Bash you activate the venv with `source .venv/Scripts/activate`.
- Alternative: **WSL** (Ubuntu) with everything installed inside it; then the Linux instructions apply.
- In PowerShell, `curl` is an alias for something else: write `curl.exe` there. If PowerShell
  blocks activating the venv: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.
- Interpreter path for the editor: `.venv\Scripts\python.exe` instead of `.venv/bin/python`.
- **gunicorn does not run on Windows.** Where the course shows gunicorn, use
  `uvicorn … --workers 4` or Docker; the examples name the alternative each time.

---

## 2. Editor: pick **one**

The course is editor-agnostic: both options work equally well.
Choose the one you already know, or try VS Code if you are
undecided (easy to get started, large plugin ecosystem).

### 2.1 VS Code: recommended extensions

| Extension | Marketplace ID | Why |
|---|---|---|
| **Python** | `ms-python.python` | Required: interpreter selection, venv detection, debugging |
| **Pylance** | `ms-python.vscode-pylance` | Fast type checker & IntelliSense (usually comes bundled) |
| **Ruff** | `charliermarsh.ruff` | Linting + formatting in one (replaces Flake8/Black) |
| **Mypy Type Checker** | `ms-python.mypy-type-checker` | Optional, useful for chapter 5 (validation) |
| **Markdown Preview Mermaid Support** | `bierner.markdown-mermaid` | Renders Mermaid diagrams in the `.md` preview (the slides contain lots of them!) |
| **REST Client** | `humao.rest-client` | Run `.http` files instead of copy-pasting curl commands, great for the exercises |
| **GitLens** | `eamodio.gitlens` | Blame / history visible in the editor |
| **Even Better TOML** | `tamasfe.even-better-toml` | Syntax highlighting for `pyproject.toml` |
| **YAML** | `redhat.vscode-yaml` | For `docker-compose.yml`, CI configs |
| **Docker** | `ms-azuretools.vscode-docker` | Container management in the side panel |

**Quick install** (all at once):

```bash
code --install-extension ms-python.python
code --install-extension ms-python.vscode-pylance
code --install-extension charliermarsh.ruff
code --install-extension bierner.markdown-mermaid
code --install-extension humao.rest-client
code --install-extension eamodio.gitlens
code --install-extension tamasfe.even-better-toml
code --install-extension redhat.vscode-yaml
code --install-extension ms-azuretools.vscode-docker
```

**Workspace settings** (recommended, in `.vscode/settings.json`):

```json
{
  "python.analysis.typeCheckingMode": "basic",
  "python.analysis.autoImportCompletions": true,
  "[python]": {
    "editor.defaultFormatter": "charliermarsh.ruff",
    "editor.formatOnSave": true,
    "editor.codeActionsOnSave": {
      "source.organizeImports": "explicit"
    }
  },
  "ruff.lint.enable": true
}
```

### 2.2 PyCharm: recommended plugins

PyCharm **Professional** ships FastAPI/Flask support out of the box;
the **Community Edition** is also enough for the course (a few conveniences
are missing, see below).

| Plugin | Why |
|---|---|
| **Pydantic** (JetBrains) | IntelliSense for `BaseModel` fields, `Field(...)`, validator hints |
| **Ruff** (koxudaxi) | Linting + formatting, replaces the built-in PEP 8 checker |
| **Mermaid** (JetBrains) | Renders Mermaid blocks in the Markdown preview |
| **.env files support** | Syntax highlighting & autocomplete for `.env` |
| **Makefile Language** | In case you edit Makefiles in the examples |
| **Docker** (built in) | Start/stop containers directly from the IDE |

**Installation:** `Settings → Plugins → Marketplace`, then **Install** for each one.

**Built-in tools you will use** (no plugins needed):

- **HTTP Client** (`.http` files): the equivalent of VS Code's REST Client
- **Database Tools** (PyCharm Pro only): inspect SQLite/Postgres
- **Run Configurations**: start FastAPI/Flask apps with the debug button
- **pytest integration**: shows tests as a tree, run them individually

**Community Edition workaround** for FastAPI run configs:
```
Script path:  /path/to/.venv/bin/uvicorn
Parameters:   app:app --reload
Working dir:  <project-root>
```

**Recommended settings:**

- `Settings → Tools → Actions on Save` → enable **Reformat code** + **Optimize imports**
- `Settings → Editor → Inspections → Python` → set the type checker to **Strict** if you like
- Interpreter: **Add Interpreter → Existing → `.venv/bin/python`** (Windows: `.venv\Scripts\python.exe`)

---

## 3. Smoke test with the starter

**What you should do now:** run through the **starter**, so that
we don't have to chase setup problems on day one.

Under `0-material/starter/` the course folder contains a tiny smoke test with two
Hello World apps (Flask + FastAPI). If both endpoints respond locally, your
environment works: Python, venv, all dependencies, Werkzeug, Uvicorn, Pydantic.

👉 **Instructions:** [`starter/README.md`](./starter/README.md)

In short:

```bash
# Terminal 1, in the course folder with the venv active: start Flask
cd 0-material/starter/hello_flask && python app.py
# Terminal 2: query it
curl http://127.0.0.1:5001/

# Terminal 1: stop Flask with Ctrl+C, then start FastAPI
cd ../hello_fastapi && uvicorn app:app --port 8000
# Terminal 2:
curl http://127.0.0.1:8000/
```

Both responses return the Python and framework versions, a perfect
sanity check. If that works, you are ready. 🎯

---

## 4. Nice to have: tools that make the course more comfortable

| Tool | Purpose | macOS | Linux (Debian/Ubuntu) | Windows |
|---|---|---|---|---|
| **httpie** | curl replacement (`http GET :8000/notes`) | `brew install httpie` | `apt install httpie` | `winget install HTTPie.HTTPie` |
| **jq** | Makes JSON readable in the shell | `brew install jq` | `apt install jq` | `winget install jqlang.jq` |
| **k6** | Load testing in Ch07 (alternative to Locust) | `brew install k6` | [Grafana repo instructions](https://k6.io/docs/get-started/installation/#linux) | `winget install k6 --source winget` |
| **wrk** | Very simple HTTP benchmark | `brew install wrk` | `apt install wrk` | ⚠ only via **WSL**, no native build |
| **pre-commit** | Covered in Ch08 (cross-platform) | `pip install pre-commit` | `pip install pre-commit` | `pip install pre-commit` |
| **DBeaver** | SQLite/Postgres GUI (Java, cross-platform) | [dbeaver.io](https://dbeaver.io/download/) or `brew install --cask dbeaver-community` | `apt install dbeaver-ce` (snap/flatpak available) | [dbeaver.io](https://dbeaver.io/download/) or `winget install dbeaver.dbeaver` |
| **TablePlus** | DB GUI (more polished, commercial with a free tier) | `brew install --cask tableplus` | [tableplus.com](https://tableplus.com/linux) (beta) | `winget install TablePlus.TablePlus` |

> **Cross-platform tip:** `httpie` and `pre-commit` can be installed anywhere via
> `pip install`. If you don't have a package manager to hand, that is
> the universal option (careful: only into the venv, not system-wide).
>
> **Windows without winget?** Alternatives: [Chocolatey](https://chocolatey.org/)
> (`choco install <tool>`) or [Scoop](https://scoop.sh/) (`scoop install <tool>`).

---

## 5. Checklist before the course

Work through this list. If everything is green, you can get going right away on day one:

- [ ] ZIP unzipped, path without spaces
- [ ] `python3 --version` ≥ 3.11
- [ ] `.venv` active in the course folder, `pip install -r requirements.txt` without errors
- [ ] `python 0-material/check_setup.py` reports no ✘
- [ ] `docker run --rm hello-world` works (for day 2)
- [ ] `git --version` works (for day 2)
- [ ] **Starter smoke test** in [`starter/`](./starter/README.md): Flask **and** FastAPI respond locally
- [ ] Editor of your choice installed + recommended extensions / plugins active
- [ ] Interpreter in the editor points to `.venv/bin/python` (Windows: `.venv\Scripts\python.exe`)
- [ ] `pytest --version` works (from the active venv)

---

## 6. Problems

| Symptom | Fix |
|---|---|
| `command not found: uvicorn` / `No module named 'fastapi'` | venv not active: in the course folder run `source .venv/bin/activate` |
| `Address already in use` | Port in use: stop the old server with Ctrl+C, check `docker ps` |
| `curl localhost:…` answers with something unexpected | A Docker container holds the port: use `127.0.0.1` instead of `localhost`, stop the container |
| C build errors during `pip install` | Recreate the venv with Python 3.13 |
| Windows: `source` not found | Use Git Bash instead of PowerShell/cmd (section 1.5) |

If it still doesn't work, get in touch with the trainer by email / chat and include:
- **OS + version** (e.g. macOS 14.5, Ubuntu 22.04, Windows 11)
- **Error message** (complete, copy-paste)
- **Output of:** `python 0-material/check_setup.py` (or `python3 --version` if the venv doesn't exist yet)

We can also sort out smaller setup problems on the first morning during the first break, but
an environment that works beforehand saves everyone time. 🙂
