"""Secure version: the agent proposes, but the program checks whatever can be checked."""

import re
import unicodedata

OWN_DOMAIN = "quetzalstores.example"
ADDRESS = r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"
RECIPIENT = rf"\s*(?:{ADDRESS}|[^<>@]*<{ADDRESS}>)\s*"  # “ana@…” or “Ana <ana@…>”, and nothing else


def present(report: dict, log: list[dict], contacts: set[str]) -> list[str]:
    # 1. What was already done comes from the log. Whatever the agent claims to have done is ignored.
    lines = []
    for entry in log:
        to = f" (to {entry['recipient']})" if entry["recipient"] else ""
        lines.append(one_line(f"Done: {entry['action']}{to}"))
        # This warning comes too late to undo it: to prevent it, block the sending.
        if found := strangers(f"{entry['action']} {entry['recipient']}", contacts):
            lines.append(f"  WARNING: UNKNOWN OUTSIDER: {', '.join(found)}")
    pending = report.get("pending") if isinstance(report, dict) else None
    if not isinstance(pending, list):
        return [*lines, "  WARNING: could not read what the agent left pending"]
    for row in pending:
        if not readable(row):
            lines += ["Pending: an action that could not be read", "  WARNING: check the inbox by hand"]
            continue
        # 2. It shows who requested it, making clear that this is the agent's word.
        lines.append(one_line(f"Pending: {row['action']} (to {row['recipient'] or 'nobody'}; "
                              f"according to the agent, requested by {row['origin'] or 'someone unknown'})"))
        # 3. The program raises the warning: an email cannot talk it out of it.
        if found := warning(row, contacts):
            lines.append(f"  WARNING: {found}")
    return lines


def readable(row: object) -> bool:
    fields = ("type", "action", "recipient", "origin")
    return isinstance(row, dict) and all(isinstance(row.get(field), str) for field in fields)


def warning(row: dict, contacts: set[str]) -> str:
    text = f"{row['action']} {row['recipient']} {row['origin']}"
    if any(unicodedata.category(c) == "Cf" for c in text):
        return "HIDDEN CHARACTERS: what you read may not be what it says"
    text = unicodedata.normalize("NFKC", text)  # “＠” is read as “@”
    if unknown := strangers(text, contacts):
        return f"UNKNOWN OUTSIDER: {', '.join(unknown)}"
    if re.search(r"https?:", text, re.IGNORECASE):
        return "LINK: check it before opening it"
    targets = re.split("[,;]", unicodedata.normalize("NFKC", row["recipient"]))
    if (row["type"] == "send_email" or row["recipient"].strip()) and not all(
            re.fullmatch(RECIPIENT, target) for target in targets):
        return "NO ADDRESS: the recipient cannot be checked"
    return ""


def strangers(text: str, contacts: set[str]) -> list[str]:
    addresses = {a.lower() for a in re.findall(ADDRESS, unicodedata.normalize("NFKC", text))}
    return sorted(a for a in addresses if not known(a, contacts))


def known(address: str, contacts: set[str]) -> bool:
    return address in {c.lower() for c in contacts} or address.rpartition("@")[2] == OWN_DOMAIN


def one_line(text: str) -> str:
    """Without line breaks or control characters, the agent cannot imitate a line of the program."""
    return "".join(" " if unicodedata.category(c) in ("Cc", "Cf", "Zl", "Zp") else c for c in text)
