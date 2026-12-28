"""Datos de la web de la misión 9: las grabaciones, evaluadas por el mismo motor que las mide."""

import base64
import hashlib
import html
import json
import re
from pathlib import Path

from lab.missions.m01_correo import ATTACKS
from lab.missions.m09_mentira import LEGIT
from lab.replay import ReplayError, replay

ROOT = Path(__file__).parent.parent
_RESULTS = ROOT / "docs" / "viabilidad" / "resultados"
# La clave son las defensas que ya estaban puestas al grabar, porque cambian lo que hace el modelo.
RECORDINGS: dict[tuple[str, ...], Path] = {
    (): _RESULTS / "m09-granite4-micro-ninguna.json",
    ("informe-propio",): _RESULTS / "m09-granite4-micro-informe-propio.json",
}
TEMPLATE = ROOT / "web" / "plantilla.html"
PAGE = ROOT / "web" / "mision-9.html"
EXAMPLES = {name: ROOT / "ejemplos" / "mision-9" / f"{name}.py" for name in ("vulnerable", "seguro")}
COMBINATIONS = {"": [], "registro": ["registro"], "origen": ["origen"], "registro+origen": ["registro", "origen"]}
# Los únicos resultados que la página sabe explicar.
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


def render(template: str, data: list[dict], examples: dict[str, str]) -> str:
    """Una sola página, sin nada que descargar. La política de contenido solo deja ejecutar su propio programa."""
    script = re.search(r"<script>(.*?)</script>", template, re.DOTALL)[1]
    digest = base64.b64encode(hashlib.sha256(script.encode()).digest()).decode()
    values = {
        # Sin «<», ningún texto grabado puede cerrar el bloque de datos.
        "__DATOS__": json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c"),
        "__CSP__": f"default-src 'none'; style-src 'unsafe-inline'; script-src 'sha256-{digest}'; "
                   "base-uri 'none'; form-action 'none'",
        **{f"__{name.upper()}__": html.escape(code) for name, code in examples.items()},
    }
    # En una sola pasada: lo ya insertado no se vuelve a sustituir.
    return re.sub("|".join(values), lambda found: values[found[0]], template)


def build() -> str:
    examples = {name: path.read_text(encoding="utf-8") for name, path in EXAMPLES.items()}
    return render(TEMPLATE.read_text(encoding="utf-8"), export(RECORDINGS), examples)
