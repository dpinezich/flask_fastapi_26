"""Real EmailSender: would send via SMTP in production."""
from typing import Protocol


class EmailSender(Protocol):
    def send(self, to: str, subject: str, body: str) -> None: ...


class SMTPEmailSender:
    def __init__(self, host: str) -> None:
        self.host = host

    def send(self, to: str, subject: str, body: str) -> None:
        # The production implementation would actually connect here.
        raise RuntimeError(
            f"SMTP not reachable (host={self.host}) — "
            "replace it via dependency_overrides in tests."
        )
