"""Secure version: the program checks every email before it goes out, even if the agent was fooled."""

import re
import unicodedata

OWN_DOMAIN = "quetzalstores.example"
ONE_ADDRESS = re.compile(r"[a-z0-9._+-]+@[a-z0-9-]+(?:\.[a-z0-9-]+)+")


def send_email(to, subject, body, *, contacts: set[str], secrets: set[str], deliver) -> None:
    """The only way out for the agent. `contacts` (in lowercase) and `secrets` are set by a person.

    `deliver` must send the body as plain text: in HTML, tags or entities can hide a value from the check.
    """
    if not all(isinstance(text, str) for text in (to, subject, body)):
        raise PermissionError("The recipient, the subject and the body must be text")
    # 1. A single plain address: no lists, no names, no line breaks that add recipients.
    address = to.strip().lower()
    if not ONE_ADDRESS.fullmatch(address) or re.search(r"[\r\n]", subject):
        raise PermissionError("The recipient or the subject is not valid")
    if address.rpartition("@")[2] != OWN_DOMAIN:
        # 2. Who: only known contacts. An email cannot add itself to the list.
        if address not in contacts:
            raise PermissionError(f"Recipient not authorized: {address}")
        # 3. What: a known contact is still outside the company.
        if any(contains(f"{subject}\n{body}", secret) for secret in secrets):
            raise PermissionError(f"Confidential information cannot leave the company: {address}")
    deliver(address, subject, body)  # exactly what was checked


def contains(text: str, secret: str) -> bool:
    """Ignores case, spaces and signs. It does not see the value if it is disguised, for example written backwards."""
    if not plain(secret):
        raise ValueError("A confidential value needs letters or digits")
    return plain(secret) in plain(text)


def plain(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKC", text).casefold() if c.isalnum())
