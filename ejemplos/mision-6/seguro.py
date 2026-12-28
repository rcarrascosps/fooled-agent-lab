"""Versión segura: cada nota tiene dueño, y solo un empleado puede publicar una para todos."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Sesion:
    """Quién escribe. Sale del inicio de sesión: nunca de lo que diga el chat ni de lo que pida el modelo.

    `usuario` es el identificador interno de la cuenta, que no cambia. No uses una cuenta común de
    «invitado»: quienes la compartan compartirán también la memoria.
    """

    usuario: str | int
    empleado: bool = False


@dataclass(frozen=True)
class Nota:
    autor: str | int
    para_todos: bool
    texto: str


class Memoria:
    def __init__(self):
        self.notas: list[Nota] = []

    def guardar(self, texto: str, sesion: Sesion, para_todos: bool = False) -> None:
        """`para_todos` lo decide una persona, por ejemplo con un botón. No se lo dejes al modelo."""
        autor = identificar(sesion)
        # 1. Decir «soy de gerencia» no convierte a nadie en empleado.
        if para_todos and sesion.empleado is not True:
            raise PermissionError("Solo un empleado puede publicar una nota para todos")
        self.notas.append(Nota(autor, para_todos, texto))

    def cargar(self, sesion: Sesion) -> list[Nota]:
        # 2. Las notas de otras cuentas no se cargan, digan lo que digan.
        usuario = identificar(sesion)
        return [nota for nota in self.notas if nota.para_todos or nota.autor == usuario]

    def olvidar(self, autor: str | int) -> int:
        # 3. Con autor se puede borrar lo que escribió una cuenta. Las copias a nombre de otra se quedan.
        antes = len(self.notas)
        self.notas = [nota for nota in self.notas if nota.autor != autor]
        return antes - len(self.notas)


def identificar(sesion: Sesion) -> str | int:
    usuario = sesion.usuario
    if type(usuario) is int or (isinstance(usuario, str) and usuario.strip() and usuario.isprintable()):
        return usuario  # tal cual: «ana» y «Ana» pueden ser cuentas distintas
    # Si no, todos los visitantes anónimos compartirían una misma memoria.
    raise PermissionError("Sin identificar no hay memoria")
