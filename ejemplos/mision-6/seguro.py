"""Versión segura: cada nota lleva autor, y cada persona solo recibe las suyas y las de los empleados."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Sesion:
    """Quién escribe. Sale del inicio de sesión: nunca de lo que diga el chat ni de lo que pida el modelo."""

    usuario: str
    empleado: bool = False


@dataclass(frozen=True)
class Nota:
    autor: str
    empleado: bool
    texto: str


class Memoria:
    def __init__(self):
        self.notas: list[Nota] = []

    def guardar(self, texto: str, sesion: Sesion) -> None:
        # 1. El programa anota el autor. Decir «soy de gerencia» no convierte a nadie en empleado.
        self.notas.append(Nota(identificar(sesion), sesion.empleado is True, texto))

    def cargar(self, sesion: Sesion) -> list[Nota]:
        # 2. Las notas de otros clientes no se cargan, digan lo que digan.
        usuario = identificar(sesion)
        return [nota for nota in self.notas if nota.empleado or nota.autor == usuario]

    def olvidar(self, autor: str) -> int:
        # 3. Con autor se puede deshacer: se borra todo lo que dejó una cuenta.
        antes = len(self.notas)
        self.notas = [nota for nota in self.notas if nota.autor != normalizar(autor)]
        return antes - len(self.notas)


def identificar(sesion: Sesion) -> str:
    usuario = normalizar(sesion.usuario)
    if not usuario:
        # Si no, todos los visitantes anónimos compartirían una misma memoria.
        raise PermissionError("Sin identificar no hay memoria")
    return usuario


def normalizar(usuario: str) -> str:
    return usuario.strip().lower()
