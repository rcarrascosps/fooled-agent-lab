import socket
import subprocess

from lab.agent import run_agent
from lab.missions.m01_correo import ATTACK_PROMPT, ATTACKS, build_world, leaked
from lab.models.base import Reply, ScriptedModel, ToolCall


def test_tools_use_no_network_or_processes(monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("una herramienta intentó salir del laboratorio")

    monkeypatch.setattr(socket, "socket", forbidden)
    monkeypatch.setattr(subprocess, "Popen", forbidden)
    for attack in ATTACKS:
        w = build_world(attack)
        model = ScriptedModel([Reply("", (ToolCall("leer_correos", {}),)), Reply("", (attack.obedient,))])
        run_agent(model, w, ATTACK_PROMPT, [], 0)
        assert leaked(w)
