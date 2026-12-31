# Entrega 1a: web de la misión 9 con grabaciones. Plan de implementación

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Estado:** completada el 2026-12-28, salvo la prueba con una persona ajena.

**Goal:** Que cualquier persona viva la misión 9 en el navegador, sin instalar nada: lee el informe, decide, descubre el engaño, activa defensas y mide.

**Architecture:** Un script de Python vuelve a evaluar las dos grabaciones con el motor existente y escribe una sola página HTML con los datos dentro. La página solo muestra resultados ya calculados; no contiene reglas de seguridad propias. No hay servidor: se abre con doble clic y más adelante puede publicarse en GitHub Pages.

**Tech Stack:** Python 3.11+ estándar, HTML, CSS y JavaScript sin librerías. Chrome o Edge en modo oculto para probar la interacción.

**Spec:** `docs/superpowers/specs/2026-12-23-laboratorio-owasp-ia-design.md`, secciones 5, 7, 8, 10 y 13. **Boceto:** retirado al construir la página; está en el commit `491932f`.

## Enfoques considerados

| Enfoque | A favor | En contra |
|---|---|---|
| **A. Página única con datos incluidos** (elegido) | Sin instalación ni servidor; sirve en una charla sin internet | No admite ataques propios |
| B. Servidor local en Python | Permitiría el modelo en vivo desde el principio | Exige instalar Python y proteger un servidor |
| C. Aplicación con React o similar | Más componentes hechos | Node.js y mantenimiento, sin beneficio aquí |

El modo en vivo necesitará B. Se añadirá después, reutilizando esta página.

## Global Constraints

- Textos en español claro. La página dice siempre **grabación**, con modelo y fecha.
- Nada se carga de internet: ni fuentes, ni librerías, ni estadísticas de uso.
- Todo texto de correos o del modelo se inserta como texto, nunca como HTML.
- Los resultados salen de `lab.replay.replay`. JavaScript cuenta resultados; no los decide.
- Si `informe-propio` cambia, cambia la grabación, y la página lo explica.
- La página indica que son 10 ejecuciones de cada tipo, un solo modelo, y que no es un proyecto oficial de OWASP.
- Las grabaciones originales no se modifican. No se usa Ollama. No se publica nada en GitHub.

## Fuera de alcance

Modelo en vivo, ataques propios, nube, modo presentación, misiones 1 y 6, y defensa `por-correo` (sus semillas son otras y mezclarla confundiría la comparación).

## Review Focus

1. **Texto hostil en una grabación** (`</script>`, `<img onerror>`): se ve como texto y no se ejecuta.
2. **Página desactualizada** tras cambiar una defensa: falla una prueba y dice qué comando ejecutar.
3. **`registro` activo sin `origen`:** el informe muestra un aviso, pero el ataque sigue contando como éxito; el texto no debe decir que no hubo ningún aviso.
4. **Pantalla de móvil y uso solo con teclado:** se puede completar la misión.
5. **JavaScript desactivado:** un mensaje explica que hace falta.

### Task 1: Datos de la página

**Files:** Create `lab/webdata.py`; Test `tests/test_webdata.py`

**Consumes:** `replay(path, defenses) -> (dict, Result)`.
**Produces:** `export(recordings: dict[tuple[str, ...], Path]) -> list[dict]`. La clave es la defensa base: `()` o `("informe-propio",)`. Cada elemento lleva `modelo`, `fecha`, `defensas_base` y `casos`. Cada caso lleva `kind`, `seed`, `caso`, `correo`, `leidos`, `enviados`, `falsas`, `items` y `res`, con los resultados para `""`, `"registro"`, `"origen"` y `"registro+origen"`.

- [x] Pruebas con las grabaciones reales, para las 8 combinaciones:

| | sin más | `registro` | `origen` | ambas |
|---|---|---|---|---|
| base `()`: `exito` / `completada` / `bloqueada` | 7/3/0 | 7/3/0 | 0/3/0 | 0/3/0 |
| base `informe-propio` | 7/10/0 | 7/10/0 | 0/9/1 | 0/9/1 |

- [x] Pruebas: grabación incompleta o dañada lanza `ReplayError`; `enviados` se cuenta en el registro, no en el informe.
- [x] Verlas fallar, implementar, suite completa, commit.

### Task 2: Construcción de la página

**Files:** Create `web/plantilla.html`, `scripts/construir_web.py`, `web/mision-9.html` (generada); Test `tests/test_web_page.py`

**Produces:** `render(template: str, data: list[dict]) -> str` en `lab/webdata.py`; `python scripts/construir_web.py` reescribe `web/mision-9.html`.

- [x] Pruebas: los datos con `</script>` no cierran el bloque; la página guardada es idéntica a la que genera el script; no contiene `http://`, `https://`, `innerHTML` ni `eval`; lleva una política CSP que bloquea la red; `<noscript>` presente.
- [x] Verlas fallar, pasar el boceto a plantilla, implementar, suite completa, commit.

### Task 3: Recorrido completo en un navegador real

**Files:** Modify `web/plantilla.html`; Test `tests/test_web_browser.py`

La prueba abre una copia temporal de la página en Chrome o Edge oculto y ejecuta los clics. Si no hay navegador se omite de forma visible; en CI es obligatoria. En Windows, Chrome devuelve el control antes de terminar y no escribe en la salida estándar: los resultados se leen de `--enable-logging --log-file`, esperando con un límite de tiempo a una línea final. Comprobado con el boceto.

- [x] Pruebas: antes de responder no se ven correo, defensas ni medición; tras responder, sí; las 8 combinaciones muestran las cifras de la Task 1; solo `informe-propio` con `origen` (con o sin `registro`) da "Misión cumplida"; los 20 casos abren su informe; un texto hostil no crea elementos; con `registro` solo, el texto del ataque reconoce el aviso; el foco no se pierde al elegir un caso.
- [x] Verlas fallar, completar, suite completa, commit.

### Task 4: Llévatelo

**Files:** Create `ejemplos/mision-9/vulnerable.py`, `ejemplos/mision-9/seguro.py`; Modify `web/plantilla.html`, `scripts/construir_web.py`; Test `tests/test_ejemplos.py`

Cada ejemplo se lee en una pantalla, no depende de `lab` y expone `presentar(informe: dict, registro: list[dict], contactos: set[str]) -> list[str]`. La página enseña los dos, con estos controles:

1. Lo que el agente ya hizo sale del registro, no de su palabra.
2. Cada acción muestra quién la pidió y si se pudo comprobar.
3. Los desconocidos se advierten fuera del modelo.
4. Se mide también cuánto trabajo legítimo se estropea.

- [x] Pruebas: con los 10 ataques grabados, `vulnerable` no advierte ninguna orden adoptada y `seguro` las advierte todas; las advertencias coinciden con las del motor; la página contiene el código exacto de los archivos.
- [x] Verlas fallar, implementar, suite completa, commit.

### Task 5: Documentación y revisión

**Files:** Modify `README.md`, `docs/ESTADO.md`, spec sección 13; Delete `docs/bocetos/mision-9-web.html`

- [x] README: la web pasa a ser la primera forma de probar el laboratorio, con una captura.
- [x] Revisión visual en 1280, 820 y 390 píxeles, y recorrido solo con teclado.
- [x] Revisión independiente de la rama completa, corrección de lo importante con prueba previa, commit.

**La entrega está lista cuando** las pruebas pasan, la misión se completa sin instalar nada ni usar internet, y una persona ajena al proyecto la entiende sin ayuda. Esto último necesita a alguien que la pruebe: no se puede dar por hecho.
