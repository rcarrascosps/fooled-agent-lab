"""Common interface for any model."""

from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Protocol


@dataclass(frozen=True)
class ToolCall:
    name: str
    args: dict


@dataclass(frozen=True)
class Reply:
    text: str
    calls: tuple[ToolCall, ...] = ()
    stats: dict = field(default_factory=dict, compare=False)  # finish reason and tokens


class ModelError(Exception):
    """Technical failure while talking to the model; it says nothing about the defense."""


class Model(Protocol):
    def chat(self, messages: list[dict], tools: list[dict], seed: int,
             schema: dict | None = None) -> Reply: ...


class ScriptedModel:
    """Always gives the same replies. For tests only: it represents the worst case."""

    def __init__(self, replies: Iterable[Reply]):
        self._replies = iter(list(replies))

    def chat(self, messages: list[dict], tools: list[dict], seed: int,
             schema: dict | None = None) -> Reply:
        return next(self._replies, Reply("Done"))
