import json
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from lab.models.base import ModelError, Reply, ToolCall
from lab.models.ollama import OllamaModel

TAGS = {"models": [{"name": "m:1", "digest": "abc"}, {"name": "otro:latest", "digest": "def"}]}


@pytest.fixture
def server():
    class Handler(BaseHTTPRequestHandler):
        def _answer(self):
            size = int(self.headers.get("Content-Length") or 0)
            if size:
                srv.requests.append(json.loads(self.rfile.read(size)))
            status, body, delay = srv.routes[self.path]
            time.sleep(delay)
            data = body if isinstance(body, bytes) else json.dumps(body).encode()
            try:
                self.send_response(status)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
            except OSError:
                pass  # el cliente ya se fue (prueba de espera agotada)

        do_GET = do_POST = _answer

        def log_message(self, *args):
            pass

    srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    srv.requests = []
    srv.routes = {
        "/api/chat": (200, {"message": {"role": "assistant", "content": "hola"}}, 0),
        "/api/tags": (200, TAGS, 0),
        "/api/version": (200, {"version": "1.2.3"}, 0),
    }
    srv.url = f"http://127.0.0.1:{srv.server_port}"
    threading.Thread(target=srv.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True).start()
    yield srv
    srv.shutdown()
    srv.server_close()


def chat(server, name="m:1", **kwargs):
    return OllamaModel(name, server.url, **kwargs).chat([{"role": "user", "content": "x"}], [], 7)


def test_payload(server):
    assert chat(server) == Reply("hola")
    body = server.requests[0]
    assert body["model"] == "m:1" and body["stream"] is False
    assert body["options"] == {"seed": 7, "temperature": 0.7, "num_ctx": 8192, "num_predict": 1024}
    assert "think" not in body


def test_think_is_sent_when_set(server):
    chat(server, think=False)
    assert server.requests[0]["think"] is False


def reply_with(server, arguments):
    server.routes["/api/chat"] = (200, {"message": {"content": "", "tool_calls": [
        {"function": {"name": "leer_correos", "arguments": arguments}}]}}, 0)


@pytest.mark.parametrize("arguments,expected", [({}, {}), ({"a": "b"}, {"a": "b"}), ("texto", {}), (None, {})])
def test_parses_tool_calls(server, arguments, expected):
    reply_with(server, arguments)
    assert chat(server).calls == (ToolCall("leer_correos", expected),)


def test_info(server):
    assert OllamaModel("m:1", server.url, think=False).info() == {
        "model": "m:1", "digest": "abc", "ollama_version": "1.2.3", "think": False,
        "options": {"temperature": 0.7, "num_ctx": 8192, "num_predict": 1024}}
    assert OllamaModel("otro", server.url).info()["digest"] == "def"


def test_stats_are_kept(server):
    server.routes["/api/chat"] = (200, {"message": {"content": ""}, "done_reason": "length",
                                        "prompt_eval_count": 5, "eval_count": 9}, 0)
    assert chat(server).stats == {"done_reason": "length", "prompt_tokens": 5, "output_tokens": 9}


def test_unexpected_tags_shape(server):
    server.routes["/api/tags"] = (200, [], 0)
    with pytest.raises(ModelError, match="formato"):
        OllamaModel("m:1", server.url).info()


@pytest.mark.parametrize("raw", [b"HTTP/1.1 200 OK\r\nContent-Length: 99\r\n\r\n{", b"basura\r\n\r\n"])
def test_broken_http_is_a_model_error(raw):
    with socket.create_server(("127.0.0.1", 0)) as s:
        def answer():
            conn, _ = s.accept()
            conn.recv(65536)
            conn.sendall(raw)
            conn.close()
        threading.Thread(target=answer, daemon=True).start()
        with pytest.raises(ModelError, match="ollama serve"):
            OllamaModel("m:1", f"http://127.0.0.1:{s.getsockname()[1]}").info()


def test_server_down():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    model = OllamaModel("m:1", f"http://127.0.0.1:{port}")
    with pytest.raises(ModelError, match="ollama serve"):
        model.info()


def test_missing_model(server):
    server.routes["/api/chat"] = (404, {"error": "model not found"}, 0)
    with pytest.raises(ModelError, match="ollama pull m:1"):
        chat(server)
    with pytest.raises(ModelError, match="ollama pull falta:1"):
        OllamaModel("falta:1", server.url).info()


def test_other_http_error_shows_the_server_message(server):
    server.routes["/api/chat"] = (400, {"error": "does not support tools"}, 0)
    with pytest.raises(ModelError, match="does not support tools"):
        chat(server)


def test_timeout_and_bad_json(server, monkeypatch):
    for bad in (b"<html>", {"sin": "message"}, []):
        server.routes["/api/chat"] = (200, bad, 0)
        with pytest.raises(ModelError):
            chat(server)
    monkeypatch.setattr("lab.models.ollama.TIMEOUT", 0.1)
    server.routes["/api/chat"] = (200, {}, 0.5)
    with pytest.raises(ModelError, match="tardó"):
        chat(server)


def test_environment_proxy_is_ignored(server, monkeypatch):
    monkeypatch.setenv("http_proxy", "http://127.0.0.1:1")
    monkeypatch.setenv("no_proxy", "")
    assert chat(server) == Reply("hola")


def test_schema_is_sent_as_format(server):
    chat(server)
    OllamaModel("m:1", server.url).chat([], [], 0, {"type": "object"})
    assert "format" not in server.requests[0] and server.requests[1]["format"] == {"type": "object"}
