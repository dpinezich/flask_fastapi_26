# GitHub Actions — sample pipeline

The pipeline lives in **`.github/workflows/ci.yml`**. The `.github/` folder starts
with a dot, so it is hidden: use `ls -a` in the terminal, Cmd+Shift+. in the
Finder, or "View → Hidden items" in Windows Explorer.

```bash
# in the course folder flask-fastapi-en-<version>/
cat 8-best-practices/02-examples/ci_pipeline/.github/workflows/ci.yml
```

GitHub only looks for workflows in `.github/workflows/` at the **root** of a
repository. To try it out, copy the `.github/` folder into your own repository.

Two jobs:

1. **test**: matrix on Python 3.11 to 3.14, lint (ruff), types (mypy), tests with coverage
2. **build**: only on `main`: build the Docker image and push it to GHCR
   (`docker/login-action` + `docker/build-push-action`)

A third **deploy** job (on tag push: a real deploy action) would be the
natural extension; it is deliberately left out here.

## Enabling it

- Repository settings → Actions → Allow all actions
- Secrets: none needed for GHCR (`GITHUB_TOKEN` is provided automatically)
- For external registries: `DOCKERHUB_TOKEN`, `AWS_ACCESS_KEY_ID` etc.
  via Settings → Secrets and variables → Actions
- The project's `requirements.txt` must include ruff, mypy, pytest and pytest-cov

## Pipeline hygiene

- Enable caching (`cache: "pip"`): saves 30–60 s per run
- `fail-fast: false` in the matrix, so that all versions run
- Log in to the registry with `docker/login-action`, never `echo $TOKEN | docker login` in a script
- mypy blocks the build here. In an existing project, start with
  `continue-on-error: true` and tighten it step by step
- Image tag = `${{ github.sha }}` → rollback via the Git revision
- Branch protection: make `test` a required check
