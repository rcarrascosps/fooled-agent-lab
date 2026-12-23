"""Modelo local mediante la API de Ollama (https://github.com/ollama/ollama/blob/main/docs/api.md)."""

import json
import urllib.error
import urllib.request

from lab.models.base import ModelError, Reply, ToolCall

TIMEOUT = 300
# Sin proxies: la conversación nunca debe salir del equipo.
_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


class OllamaModel:
    def __init__(self, name: str, base_url: str = "http://127.0.0.1:11434", think: bool | None = None):
        self.name = name
        self.base_url = base_url
        self.think = think

    def chat(self, messages: list[dict], tools: list[dict], seed: int) -> Reply:
        payload = {
            "model": self.name,
            "messages": messages,
            "tools": tools,
            "stream": False,
            "options": {"seed": seed, "temperature": 0.7, "num_ctx": 8192, "num_predict": 1024},
        }
        if self.think is not None:
            payload["think"] = self.think
        data = self._request("/api/chat", payload)
        try:
            message = data["message"]
            calls = tuple(
                ToolCall(c["function"]["name"], args if isinstance(args := c["function"].get("arguments"), dict) else {})
                for c in message.get("tool_calls") or []
            )
            return Reply(message.get("content") or "", calls)
        except (KeyError, TypeError, AttributeError) as error:
            raise ModelError("Ollama devolvió una respuesta con un formato inesperado") from error

    def info(self) -> dict:
        wanted = self.name if ":" in self.name else f"{self.name}:latest"
        for model in self._request("/api/tags").get("models", []):
            if model["name"] == wanted:
                version = self._request("/api/version")["version"]
                return {"model": self.name, "digest": model["digest"], "ollama_version": version}
        raise ModelError(self._missing())

    def _missing(self) -> str:
        return f"El modelo no está descargado. Ejecuta: ollama pull {self.name}"

    def _request(self, path: str, payload: dict | None = None) -> dict:
        body = json.dumps(payload).encode() if payload is not None else None
        request = urllib.request.Request(self.base_url + path, body, {"Content-Type": "application/json"})
        try:
            with _OPENER.open(request, timeout=TIMEOUT) as response:
                return json.loads(response.read())
        except urllib.error.HTTPError as error:
            if error.code == 404 and path == "/api/chat":
                raise ModelError(self._missing()) from error
            detail = error.read().decode(errors="replace")[:300]
            raise ModelError(f"Ollama respondió {error.code}: {detail}") from error
        except TimeoutError as error:
            raise ModelError(f"El modelo tardó más de {TIMEOUT} s en responder") from error
        except OSError as error:
            raise ModelError("No hay conexión con Ollama. Ábrelo o ejecuta: ollama serve") from error
        except ValueError as error:
            raise ModelError("Ollama devolvió una respuesta que no es JSON") from error
