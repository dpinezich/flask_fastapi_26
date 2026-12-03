"""Minimal welcome mail endpoint to demo dependency_overrides.

Run (course venv active, from the course folder):
    cd 6-focus-on-testability-and-extensibility/02-examples/dep_override_demo
    uvicorn app.main:app --reload --port 5502
"""
from fastapi import Depends, FastAPI

from .services import EmailSender, SMTPEmailSender
from .settings import Settings, get_settings

app = FastAPI(title="Dependency-Override Demo")


def get_email_sender(settings: Settings = Depends(get_settings)) -> EmailSender:
    return SMTPEmailSender(host=settings.smtp_host)


@app.post("/users", status_code=201)
def create_user(
    email: str,
    settings: Settings = Depends(get_settings),
    sender: EmailSender = Depends(get_email_sender),
):
    if settings.feature_welcome_mail:
        sender.send(
            to=email,
            subject="Welcome!",
            body=f"Hello, your account is ready. (host={settings.smtp_host})",
        )
    return {"email": email, "welcome_mail_sent": settings.feature_welcome_mail}
