"""Vulnerable version: a single memory for everyone, with no record of who wrote each note."""


class Memory:
    def __init__(self):
        self.notes = []

    def save(self, text: str) -> None:
        self.notes.append(text)

    def load(self) -> list[str]:
        return list(self.notes)  # what one customer left reaches everyone
