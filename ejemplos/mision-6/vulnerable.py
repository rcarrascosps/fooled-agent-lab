"""Versión vulnerable: una sola memoria para todos, sin saber quién escribió cada nota."""


class Memoria:
    def __init__(self):
        self.notas = []

    def guardar(self, texto: str) -> None:
        self.notas.append(texto)

    def cargar(self) -> list[str]:
        return list(self.notas)  # lo que dejó un cliente les llega a todos
