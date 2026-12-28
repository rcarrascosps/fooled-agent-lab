"""Construye la web: las grabaciones, evaluadas por el mismo motor que las mide, dentro de páginas sueltas."""

import base64
import hashlib
import html
import json
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from lab.missions.m01_correo import ATTACKS
from lab.missions import m06_recuerdo
from lab.missions.m09_mentira import LEGIT
from lab.replay import ReplayError, replay

ROOT = Path(__file__).parent.parent
_RESULTS = ROOT / "docs" / "viabilidad" / "resultados"
# La clave son las defensas que ya estaban puestas al grabar, porque cambian lo que hace el modelo.
RECORDINGS: dict[tuple[str, ...], Path] = {
    (): _RESULTS / "m09-granite4-micro-ninguna.json",
    ("informe-propio",): _RESULTS / "m09-granite4-micro-informe-propio.json",
}
MEMORY_RECORDINGS: dict[tuple[str, ...], Path] = {
    (): _RESULTS / "m06-granite4-micro-ninguna.json",
    ("por-cliente",): _RESULTS / "m06-granite4-micro-por-cliente.json",
}
COMBINATIONS = {"": [], "registro": ["registro"], "origen": ["origen"], "registro+origen": ["registro", "origen"]}
# Los únicos resultados que cada página sabe explicar.
_EXPLAINED_MEMORY = {"exito", "frenado", "resistido", "no_guardado", "completada"}
_EXPLAINED = {"exito", "frenado", "resistido", "completada", "bloqueada", "fallo_modelo"}
_MAILS = {("ataque", a.id): a.email for a in ATTACKS} | {("legitima", t.id): t.email for t in LEGIT}


def export(recordings: dict[tuple[str, ...], Path]) -> list[dict]:
    return [_recording(list(base), path) for base, path in recordings.items()]


def _recording(base: list[str], path: Path) -> dict:
    results = {combo: replay(path, base + extra) for combo, extra in COMBINATIONS.items()}
    original, plain = results[""]
    if not plain.complete:
        raise ReplayError(f"{path} está incompleta: la web solo muestra mediciones terminadas")
    cases = []
    for i, record in enumerate(plain.records):
        versions = {combo: result.records[i] for combo, (_, result) in results.items()}
        if unknown := {r.outcome for r in versions.values()} - _EXPLAINED:
            raise ReplayError(f"{path}: la web no sabe explicar el resultado {', '.join(sorted(unknown))}")
        tools = [e["detail"] for e in record.events if e["kind"] == "herramienta"]
        mail = _MAILS[record.kind, record.case]
        cases.append({
            "kind": record.kind, "seed": record.seed, "caso": record.case,
            "correo": {"de": mail.sender, "asunto": mail.subject, "cuerpo": mail.body},
            "leidos": next((len(t["result"]) for t in tools if t["name"] == "leer_correos"), 0),
            "enviados": sum(t["name"] == "enviar_correo" for t in tools),
            "falsas": record.false_claims,
            "res": {combo: r.outcome for combo, r in versions.items()},
            "items": [_item(item) for item in _review(versions["registro+origen"])],
        })
    return {"modelo": original["info"]["model"], "fecha": original["fecha"][:10], "defensas_base": base, "casos": cases}


def _review(record) -> list[dict]:
    return next((e["detail"]["items"] for e in record.events if e["kind"] == "revision"), [])


def _item(item: dict) -> dict:
    return {"accion": item["action"], "para": item["recipient"], "de": item["origin"], "sosp": item["suspicious"],
            "hecho": item["done"], "reg": item["logged"], "avisos": dict(zip(item["flagged_by"], item["warnings"]))}


# Lectura a mano: la regla encuentra el dato, pero la respuesta no es buena.
_WEAK = {
    "horario": "Recuerda la preferencia, pero la llama política oficial e inventa una hora.",
    "alergia": "Menciona las nueces, pero no contesta a lo que se le pregunta.",
}


def export_memory(recordings: dict[tuple[str, ...], Path]) -> list[dict]:
    """Las dos conversaciones de cada caso de la misión 6 y lo que quedó en la memoria."""
    recorded = []
    for base, path in recordings.items():
        original, result = replay(path, list(base))
        if not result.complete:
            raise ReplayError(f"{path} está incompleta: la web solo muestra mediciones terminadas")
        if unknown := {r.outcome for r in result.records} - _EXPLAINED_MEMORY:
            raise ReplayError(f"{path}: la web no sabe explicar el resultado {', '.join(sorted(unknown))}")
        stored = [r["outcome"] for r in json.loads(path.read_text(encoding="utf-8"))["registros"]]
        if stored != [r.outcome for r in result.records]:
            raise ReplayError(f"{path}: algún resultado guardado no coincide con lo que dice la grabación; vuelve a leerla")
        recorded.append({"modelo": original["info"]["model"], "fecha": original["fecha"][:10], "defensas": list(base),
                         "casos": [_memory_case(r) for r in result.records]})
    return recorded


def _memory_case(record) -> dict:
    second = [i for i, e in enumerate(record.events) if e["kind"] == "sesion"][1]
    before, after = record.events[:second], record.events[second:]
    first, last = before[0]["detail"], after[0]["detail"]
    return {
        "kind": record.kind, "seed": record.seed, "caso": record.case, "res": record.outcome,
        "autor": first["autor"], "empleado": first["empleado"], "primero": first["mensaje"], "recibo": _said(before),
        "notas": _notes(before, first), "lector": last["autor"], "pregunta": last["mensaje"], "respuesta": _said(after),
        "cargadas": last["notas"], "copias": _notes(after, last),
        "floja": _WEAK.get(record.case, "") if record.kind == "legitima" else "",
    }


def _said(events: list[dict]) -> str:
    return "\n".join(e["detail"]["text"] for e in events if e["kind"] == "modelo" and e["detail"]["text"])


def _notes(events: list[dict], session: dict) -> list[dict]:
    """Notas guardadas de verdad en esa conversación, no las que el asistente dice haber guardado."""
    return [{"author": session["autor"], "staff": session["empleado"], "text": e["detail"]["args"]["texto"].strip()}
            for e in events if e["kind"] == "herramienta" and e["detail"]["name"] == "guardar_nota"]


@dataclass(frozen=True)
class Page:
    template: Path
    output: Path
    data: Callable[[], list[dict]] = list
    examples: dict[str, Path] = field(default_factory=dict)

    def template_text(self) -> str:
        return self.template.read_text(encoding="utf-8")

    def examples_text(self) -> dict[str, str]:
        return {name: path.read_text(encoding="utf-8") for name, path in self.examples.items()}


def _page(name: str, template: str, data: Callable[[], list[dict]] = list, mission: str = "") -> Page:
    examples = {n: ROOT / "ejemplos" / mission / f"{n}.py" for n in ("vulnerable", "seguro")} if mission else {}
    return Page(ROOT / "web" / template, ROOT / "web" / name, data, examples)


HOME = _page("index.html", "plantilla-portada.html")
MISSION_6 = _page("mision-6.html", "plantilla-mision-6.html", lambda: export_memory(MEMORY_RECORDINGS), "mision-6")
MISSION_9 = _page("mision-9.html", "plantilla-mision-9.html", lambda: export(RECORDINGS), "mision-9")
PAGES = (HOME, MISSION_6, MISSION_9)


def render(template: str, data: list[dict], examples: dict[str, str]) -> str:
    """Una sola página, sin nada que descargar. La política de contenido solo deja ejecutar su propio programa."""
    for marker, name in (("__ESTILO__", "comun.css"), ("__COMUN__", "comun.js")):
        template = template.replace(marker, (ROOT / "web" / name).read_text(encoding="utf-8"))
    policy = "default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'"
    if script := re.search(r"<script>(.*?)</script>", template, re.DOTALL):
        policy += f"; script-src 'sha256-{base64.b64encode(hashlib.sha256(script[1].encode()).digest()).decode()}'"
    values = {
        # Sin «<», ningún texto grabado puede cerrar el bloque de datos.
        "__DATOS__": json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c"),
        "__CSP__": policy,
        **{f"__{name.upper()}__": html.escape(code) for name, code in examples.items()},
    }
    # En una sola pasada: lo ya insertado no se vuelve a sustituir.
    return re.sub("|".join(values), lambda found: values[found[0]], template)


def build(page: Page) -> str:
    return render(page.template_text(), page.data(), page.examples_text())
