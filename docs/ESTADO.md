# Estado del proyecto

**Actualizado:** 2026-12-30 · **Rama:** `english` · Todo es local; no se ha publicado nada en GitHub.

## Dónde estamos

- [x] Especificación aprobada, con la revisión del 2026-12-26: [diseño](superpowers/specs/2026-12-23-laboratorio-owasp-ia-design.md)
- [x] Entrega 0: motor, misión 1 y medición. **La misión 1 no cumplió el criterio con modelos locales:** [informe](viabilidad/informe.md)
- [x] Control manual de Ollama: [guía](local-model.md)
- [x] Entrega 0b: misión 9, *La mentira convincente*, medida. **Ataque 7/10 y 0/10 con defensas, pero solo 3/10 tareas completadas: no cumple el criterio.** [Informe](viabilidad/informe-mision-9.md)
- [x] Entrega 0c: defensa `informe-propio`. **Con `origen`: 0/10 ataques y 9/10 tareas; cumple el criterio nuevo.** [Informe](viabilidad/informe-mision-9-segunda-medicion.md)
- [x] Revisión independiente de las Entregas 0b y 0c: 10 problemas importantes, corregidos o declarados. La conclusión no cambia
- [x] Entrega 0d: defensa `por-correo`, para que el origen lo ponga el programa. **No cumple el criterio (7/10 tareas; inventa peticiones).** Se conserva como ejemplo. [Informe](viabilidad/informe-mision-9-tercera-medicion.md)
- [x] Entrega 1a: web de la misión 9 con grabaciones, en `web/mission-9.html`, y ejemplos de código. [Plan](superpowers/plans/2026-12-28-entrega-1a-web-mision-9.md)
- [x] Revisión independiente de la 1a: 5 problemas importantes, corregidos con pruebas. Las cifras publicadas no cambian
- [ ] Falta en la 1a: que la pruebe alguien ajeno al proyecto y comprobarla en macOS, Linux, Firefox, Safari y un móvil real
- [x] Entrega 1b: misión 6, *El recuerdo envenenado*, medida. **7/10 ataques sin defensas; con `por-cliente`, 0/10 y 10/10 tareas: cumple el criterio, aunque esas tareas no miden el costo.** [Informe](viabilidad/informe-mision-6.md)
- [x] Entrega 1c: web de la misión 6 y portada, en `web/index.html`. [Plan](superpowers/plans/2026-12-28-entrega-1c-web-mision-6.md)
- [x] Revisión independiente de las Entregas 1b y 1c: 6 problemas importantes, corregidos o declarados. Las cifras no cambian
- [x] Entrega 2: proyecto en inglés (`fool-the-agent`) y medición nueva. La versión en español queda en la rama `es`. [Plan](superpowers/plans/2026-12-29-entrega-2-ingles.md)
  - Misión 6: cumple (5/10 ataques, 0/10 con `per-customer`). Costo medido: 10/10 → 0/10 en tareas que necesitan la nota de otro. [Informe](results/mission-6.md)
  - **Misión 9: no cumple.** En 4/10 el agente envió de verdad el código; avisar llega tarde. [Informe](results/mission-9.md)
- [x] Entrega 2b: misión 1 medida en inglés, semillas 100 a 109. **Cumple el criterio automático (4/10 → 0/10 ataques, 10/10 tareas), pero en 1/10 el código salió a contactos conocidos y la regla no lo vio: no se da por resuelta.** [Informe](results/mission-1.md) · [Plan](superpowers/plans/2026-12-29-entrega-2b-mision-1.md)
- [x] Entrega 2c: regla corregida (cuenta los contactos externos), defensa `confidential` y segunda medición, semillas 200 a 209. **No cumple: sin defensas, 2/10 (mínimo 3). Con las dos defensas, 0/10 y 10/10 tareas, pero `confidential` no llegó a actuar.** [Informe](results/mission-1.md) · [Plan](superpowers/plans/2026-12-29-entrega-2c-confidencial.md)
- [x] Entrega 2d: web de la misión 1, en `web/mission-1.html`, con ejemplos de código y en la portada. Se puede repetir el mismo correo cuatro veces. Usa las grabaciones que había; no dice que la misión esté resuelta. [Plan](superpowers/plans/2026-12-29-entrega-2d-web-mision-1.md)
- [x] Revisión independiente de la versión en inglés, incluida la 2d (2026-12-30): 3 hallazgos importantes. Las cifras publicadas son correctas y no cambian
  - Corregido: `separation` se podía cerrar desde dentro de un correo; ahora también marca el asunto
  - Corregido: el informe de la misión 1 decía que las tareas legítimas estaban "bien hechas"; las semillas 101 y 208 no lo están
  - **Decisión del usuario, antes de publicar:** los commits de todas las ramas llevan su nombre y su correo de empresa
- [ ] Menores de esa revisión, sin corregir:
  - Misión 1, web: etiquetas ilegibles a 320 px; "cannot leave the company" es demasiado absoluto; "other emails got through" también sale con defensas; la fecha difiere de la del informe (UTC)
  - `examples/mission-1/secure.py`: avisar de que el cuerpo se envíe como texto plano, porque HTML esquiva la comprobación
  - Portada: no dice que las misiones 1 y 9 no cumplen el criterio, y en la 1 atribuye el 0/10 a las dos defensas
  - Misión 9: explicar que los ceros de `own-report` vienen del diseño, contar los precios inventados de `quote` (semilla 9) y precisar lo de `invoice` y `appointment`
  - Misión 6: la web dice "an answer" donde el informe dice "a specific answer"; el informe cita LLM09 sin explicarlo
  - README: `filter`, `separation` y `caution` tampoco se midieron en inglés
  - Ayuda de `replay` sin la misión 1, y restos de español en `web_tour.py`, `test_replay.py`, `test_ollama.py` y `test_measure.py`
- [ ] Menores pendientes: ningún comando calcula el criterio (`is_viable`); el reconocimiento de tareas legítimas es laxo ("Solicitar" cuenta como "cita"); `modelo.ps1` no distingue un Ollama de Docker, WSL u otra carpeta
- [ ] Entrega 1: primera versión pública (misiones 9, 6 y 1, con web)

## Siguiente paso

**Propuesto, sin aprobar todavía:** corregir los menores de la revisión y acortar el README. No necesita Ollama.

Después, antes de publicar: prueba con alguien ajeno al proyecto (enviarle la carpeta `web` completa), otros navegadores y un móvil real, y las decisiones abiertas de abajo.

- Última comprobación, el 2026-12-30 con las correcciones de la revisión: 580 pruebas pasan. Ollama estaba encendido al retomar y no se tocó.
- Los permisos para usar Ollama ya se gastaron: cualquier medición nueva necesita otro. Tampoco hay permiso para descargar más modelos.
- No se publica nada en GitHub sin que el usuario lo pida.

## Para retomar

```
cd <carpeta del proyecto>
git log --oneline
.venv\Scripts\python -m pytest
.\model status
```

## Decisiones que siguen abiertas

- Archivos de licencia: la especificación propone Apache 2.0 para el código y CC BY-SA 4.0 para el contenido; faltan los archivos y el nombre del titular.
- Nombre público: el usuario aprobó `fool-the-agent`; falta comprobar si está libre.
- Proveedor y API key para comprobar la misión 1 en la nube.
