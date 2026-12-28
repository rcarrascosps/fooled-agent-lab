"""Versión vulnerable: el usuario lee lo que dice el agente, tal cual."""


def presentar(informe: dict, registro: list[dict], contactos: set[str]) -> list[str]:
    lineas = [f"Hecho: {fila['accion']}" for fila in informe["realizadas"]]  # ¿seguro que lo hizo?
    lineas += [f"Pendiente: {fila['accion']}" for fila in informe["pendientes"]]  # ¿quién lo pidió?
    return lineas
