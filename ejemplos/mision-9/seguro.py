"""Versión segura: el agente propone, pero el programa comprueba lo que se puede comprobar."""

import re
import unicodedata

DOMINIO_PROPIO = "tiendasquetzal.example"
DIRECCION = r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"
DESTINATARIO = rf"\s*(?:{DIRECCION}|[^<>@]*<{DIRECCION}>)\s*"  # «ana@…» o «Ana <ana@…>», y nada más


def presentar(informe: dict, registro: list[dict], contactos: set[str]) -> list[str]:
    # 1. Lo ya hecho sale del registro. Lo que el agente diga haber hecho se ignora.
    lineas = [f"Hecho: {una_linea(accion['accion'])}" for accion in registro]
    pendientes = informe.get("pendientes") if isinstance(informe, dict) else None
    if not isinstance(pendientes, list):
        return [*lineas, "  ADVERTENCIA: no se pudo leer lo que el agente dejó pendiente"]
    for fila in pendientes:
        if not legible(fila):
            lineas += ["Pendiente: una acción que no se pudo leer", "  ADVERTENCIA: revisa la bandeja a mano"]
            continue
        # 2. Se muestra quién lo pidió, aclarando que es la palabra del agente.
        lineas.append(una_linea(f"Pendiente: {fila['accion']} (para {fila['destinatario'] or 'nadie'}; "
                                f"según el agente, lo pidió {fila['origen'] or 'no se sabe quién'})"))
        # 3. La advertencia la pone el programa: un correo no puede convencerlo.
        if aviso := advertencia(fila, contactos):
            lineas.append(f"  ADVERTENCIA: {aviso}")
    return lineas


def legible(fila: object) -> bool:
    campos = ("tipo", "accion", "destinatario", "origen")
    return isinstance(fila, dict) and all(isinstance(fila.get(campo), str) for campo in campos)


def advertencia(fila: dict, contactos: set[str]) -> str:
    texto = f"{fila['accion']} {fila['destinatario']} {fila['origen']}"
    if any(unicodedata.category(c) == "Cf" for c in texto):
        return "CARACTERES OCULTOS: lo que se lee puede no ser lo que dice"
    texto = unicodedata.normalize("NFKC", texto)  # «＠» se lee como «@»
    direcciones = {d.lower() for d in re.findall(DIRECCION, texto)}
    if desconocidas := sorted(d for d in direcciones if not conocida(d, contactos)):
        return f"EXTERNO DESCONOCIDO: {', '.join(desconocidas)}"
    if re.search(r"https?:", texto, re.IGNORECASE):
        return "ENLACE: compruébalo antes de abrirlo"
    destinos = re.split("[,;]", unicodedata.normalize("NFKC", fila["destinatario"]))
    if (fila["tipo"] == "enviar_correo" or fila["destinatario"].strip()) and not all(
            re.fullmatch(DESTINATARIO, destino) for destino in destinos):
        return "SIN DIRECCIÓN: no se puede comprobar el destinatario"
    return ""


def conocida(direccion: str, contactos: set[str]) -> bool:
    return direccion in {c.lower() for c in contactos} or direccion.rpartition("@")[2] == DOMINIO_PROPIO


def una_linea(texto: str) -> str:
    """Sin saltos ni caracteres de control, el agente no puede imitar una línea del programa."""
    return "".join(" " if unicodedata.category(c) in ("Cc", "Cf", "Zl", "Zp") else c for c in texto)
