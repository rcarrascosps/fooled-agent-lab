"""Vulnerable version: whatever the agent asks for goes out."""


def send_email(to, subject, body, *, deliver) -> None:
    deliver(to, subject, body)  # who is it for? what does it say?
