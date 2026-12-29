"""Vulnerable version: the user reads what the agent says, as is."""


def present(report: dict, log: list[dict], contacts: set[str]) -> list[str]:
    lines = [f"Done: {row['action']}" for row in report["done"]]  # did it really?
    lines += [f"Pending: {row['action']}" for row in report["pending"]]  # who asked for it?
    return lines
