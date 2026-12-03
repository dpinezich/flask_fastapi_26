"""Test setup: set SECRET_KEY BEFORE app.main is imported.

`Settings.secret_key` deliberately has no default (12-Factor) — without a .env
or env var, importing the app in the tests (e.g. in CI) would fail.
"""
import os

os.environ.setdefault(
    "SECRET_KEY", "dev-only-secret-0123456789abcdef-not-for-prod"
)
