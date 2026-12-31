# Estado del proyecto

**Actualizado:** 2026-12-30 · **Repositorio público:** https://github.com/rcarrascosps/fooled-agent-lab (rama `main`)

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
- [x] Menores de esa revisión corregidos (2026-12-30): portada, webs, informes, README, ejemplo de la misión 1 y pruebas
- [x] Nombre público `fooled-agent-lab` (`fool-the-agent` ya lo usa otro proyecto parecido) y licencias: Apache 2.0 y CC BY-SA 4.0, a nombre de Rolando Carrasco
- [x] Entrega 3a: misión 9 con defensas que bloquean el envío, semillas 300 a 309. **Ataques 6/10 → 0/10 y ningún código fuera, pero solo 5/10 tareas (pedíamos 8): no cumple.** `confidential` no llegó a actuar. [Informe](results/mission-9.md) · [Plan](superpowers/plans/2026-12-30-entrega-3a-mision-9-bloqueo.md)
- [x] Lista de comprobación en `web/checklist.html`, imagen para compartir, guía para colaborar y formularios de GitHub
- [x] `lab attack`: cada quien escribe su propio correo, lo lanza varias veces y ve cuántas funcionó (misión 1). Comprobado con `granite4:micro` y un correo nuevo: 2 de 5 sin defensas y 0 de 5 con `recipients`. Es una comprobación de la herramienta, no una medición publicada
- [ ] Idea: que el informe diga qué se bloqueó (en las semillas 304 y 307 no lo menciona)
- [ ] Menores pendientes: ningún comando calcula el criterio (`is_viable`); el reconocimiento de tareas legítimas es laxo ("Solicitar" cuenta como "cita"); `modelo.ps1` no distingue un Ollama de Docker, WSL u otra carpeta
- [x] Entrega 1: primera versión pública (misiones 9, 6 y 1, con web)

## Siguiente paso

**El usuario hace una prueba completa el 2026-12-31** y anota dónde dudó, qué no entendió y qué le sorprendió. Al retomar, empezar por preguntarle qué encontró y ajustar los textos.

- Web: https://rcarrascosps.github.io/fooled-agent-lab/ (portada, tres misiones y lista de comprobación)
- Falta probarla en un móvil real, en Firefox y Safari, y con dos o tres personas ajenas al proyecto

**Propuesto después, sin aprobar todavía:**
1. Que el informe de la misión 9 avise de lo que se bloqueó.
2. Misión 3, *Con permisos ajenos* (ASI03, LLM02): diseño, criterio publicado antes de medir, medición y web.
3. Texto para difundirlo en LinkedIn, en español o en inglés.
4. Web en español, cuando los textos en inglés estén estables.

**Para tener en cuenta**
- Última comprobación, el 2026-12-30: 613 pruebas pasan en local. Web publicada idéntica a la del repositorio. Ollama quedó apagado.
- Antes de cada medición con Ollama se pide permiso al usuario, porque la laptop se pone lenta. Tampoco se descargan otros modelos sin preguntar.
- Un "Run failed" de GitHub con un trabajo de macOS "cancelled" suele ser falta de máquinas, no un fallo del proyecto.
- El historial público es una copia con el correo anónimo de GitHub; los identificadores de commit no coinciden con los de las ramas locales antiguas. Se trabaja en la rama local `public` y se sube con `git push origin HEAD:main`; las demás ramas locales no se suben.

## Para retomar

```
cd <carpeta del proyecto>
git switch public
git pull
git log --oneline
.venv\Scripts\python -m pytest
.\model status
```

## Decisiones que siguen abiertas

- Proveedor y API key para comprobar la misión 1 en la nube.
