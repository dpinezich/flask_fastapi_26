"""Test setup: set SECRET_KEY BEFORE app.main is imported.

`Settings.secret_key` deliberately has no default (12-factor): without a .env
or an environment variable, importing the app in the tests would fail, e.g. in
the CI from stretch goal B. This line keeps the tests independent of that.
"""
import os

os.environ.setdefault(
    "SECRET_KEY", "dev-only-secret-0123456789abcdef-not-for-prod"
)
