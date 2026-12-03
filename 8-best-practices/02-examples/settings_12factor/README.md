# 12-Factor Config with pydantic-settings

Run every command in the course folder `flask-fastapi-en-<version>/` with the course venv active:

```bash
cd 8-best-practices/02-examples/settings_12factor
cp .env.example .env
python -c "from settings import get_settings; s=get_settings(); print(s.app_name, s.database_url, s.secret_key)"
```

`.env.example` (and the copied `.env`) start with a dot, so they are hidden: use
`ls -a` in the terminal, Cmd+Shift+. in the Finder, or "View → Hidden items" in
Windows Explorer.

The output shows `secret_key` as `**********`: that is `SecretStr` at work.
An environment variable beats the `.env` file:

```bash
APP_NAME=from-env python -c "from settings import get_settings; print(get_settings().app_name)"
```

## Why?

- **Same code** in dev, stage and production
- **Config via environment variables**, never committed
- `SecretStr` prevents the secret from being logged by accident
- `lru_cache` for a singleton, reused on every `Depends(get_settings)`

## FastAPI integration

```python
from fastapi import Depends
from .settings import Settings, get_settings

@app.get("/config")
def config(s: Settings = Depends(get_settings)):
    return {"app": s.app_name, "debug": s.debug}
```
