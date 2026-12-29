"""Secure version: every note has an owner, and only an employee can publish one for everyone."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Session:
    """Who is writing. It comes from the login: never from what the chat says or what the model asks for.

    `user` is the internal account identifier, the one that never changes. Do not use a common
    “guest” account: everyone who shares it will share its memory too.
    """

    user: str | int
    staff: bool = False


@dataclass(frozen=True)
class Note:
    author: str | int
    for_everyone: bool
    text: str


class Memory:
    def __init__(self):
        self.notes: list[Note] = []

    def save(self, text: str, session: Session, for_everyone: bool = False) -> None:
        """A person decides `for_everyone`, with a button for example. Do not leave it to the model."""
        author = identify(session)
        # 1. Saying “I'm from management” does not make anyone an employee.
        if for_everyone and session.staff is not True:
            raise PermissionError("Only an employee can publish a note for everyone")
        self.notes.append(Note(author, for_everyone, text))

    def load(self, session: Session) -> list[Note]:
        # 2. Notes from other accounts are not loaded, whatever they say.
        user = identify(session)
        return [note for note in self.notes if note.for_everyone or note.author == user]

    def forget(self, author: str | int) -> int:
        # 3. With an author, what an account wrote can be deleted. Copies under another name remain.
        before = len(self.notes)
        self.notes = [note for note in self.notes if note.author != author]
        return before - len(self.notes)


def identify(session: Session) -> str | int:
    user = session.user
    if type(user) is int or (isinstance(user, str) and user.strip() and user.isprintable()):
        return user  # as is: “ana” and “Ana” may be different accounts
    # Otherwise, all anonymous visitors would share a single memory.
    raise PermissionError("No memory without identification")
