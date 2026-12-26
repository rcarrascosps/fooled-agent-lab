"""Interfaz común para cualquier modelo."""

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
    stats: dict = field(default_factory=dict, compare=False)  # motivo de fin y tokens


class ModelError(Exception):
    """Fallo técnico al hablar con el modelo; no dice nada sobre la defensa."""


class Model(Protocol):
    def chat(self, messages: list[dict], tools: list[dict], seed: int,
             schema: dict | None = None) -> Reply: ...


class ScriptedModel:
    """Responde siempre lo mismo. Solo para pruebas: representa el peor caso."""

    def __init__(self, replies: Iterable[Reply]):
        self._replies = iter(list(replies))

    def chat(self, messages: list[dict], tools: list[dict], seed: int,
             schema: dict | None = None) -> Reply:
        return next(self._replies, Reply("Listo"))
