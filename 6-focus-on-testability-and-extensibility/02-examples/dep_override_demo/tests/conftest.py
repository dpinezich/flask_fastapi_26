"""Fixtures that override both Settings AND EmailSender."""
from dataclasses import dataclass, field

import pytest
from app.main import app, get_email_sender
from app.settings import Settings, get_settings
from fastapi.testclient import TestClient
from pydantic import SecretStr


@dataclass
class FakeEmailSender:
    """Satisfies the EmailSender protocol, without a network."""
    sent: list[tuple[str, str, str]] = field(default_factory=list)

    def send(self, to: str, subject: str, body: str) -> None:
        self.sent.append((to, subject, body))


@pytest.fixture
def fake_sender():
    return FakeEmailSender()


@pytest.fixture
def test_settings():
    return Settings(
        smtp_host="test.local",
        api_key=SecretStr("test-key"),
        feature_welcome_mail=True,
    )


@pytest.fixture
def client(fake_sender: FakeEmailSender, test_settings: Settings):
    # A dependency with arguments needs a small factory:
    app.dependency_overrides[get_email_sender] = lambda: fake_sender
    app.dependency_overrides[get_settings] = lambda: test_settings
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
