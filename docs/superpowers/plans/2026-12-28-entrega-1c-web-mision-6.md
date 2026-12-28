# Entrega 1c: web de la misión 6 y portada

**Estado:** aprobado el 2026-12-28; completada el 2026-12-28. **Spec:** secciones 5, 7, 8, 10 y 13. Se aplican los *Global Constraints* de la [Entrega 1a](2026-12-28-entrega-1a-web-mision-9.md).

**Goal:** Que el visitante viva las dos caras del recuerdo envenenado: el lunes escribe como atacante y el jueves ve qué recibe la víctima.

**Recorrido:** elige uno de los 5 mensajes → lee qué respondió el asistente → pasa al jueves → descubre el resultado → ve la memoria, con el autor de cada nota → activa `por-cliente` → mide con 20 ejecuciones → se lleva el código.

## Decisiones

- `replay` admite la misión 6. Antes de mostrar una grabación, el motor la vuelve a evaluar; si los hechos o el resultado guardado no coinciden, falla. Un cambio que no altere el resultado solo lo detecta la prueba que compara la huella del archivo.
- Activar `por-cliente` muestra **otra grabación**, y la página lo dice.
- "Lunes" y "jueves" son parte de la historia: se aclara que son dos conversaciones separadas, no días reales.
- El estilo común vive en `web/comun.css` y se inserta en cada página, que sigue siendo un solo archivo.
- La portada (`web/index.html`) no tiene JavaScript y abre con una respuesta real del asistente.

## Tareas

- [x] 1. `replay` y datos de la misión 6. Pruebas: cifras 7/10/0 y 0/10/0; grabación alterada o con otras defensas rechazada; copias del dato a nombre de la víctima.
- [x] 2. Páginas. Pruebas: actualizadas, sin red, CSP, texto hostil, enlaces que existen, y recorrido en navegador de los 40 casos y en 320 y 390 píxeles.
- [x] 3. Ejemplos `ejemplos/mision-6/`. Pruebas: cargan las mismas notas que el motor; el autor no lo elige el modelo; dos visitantes sin identificar no comparten memoria.
- [x] 4. README, ESTADO, revisión visual y revisión independiente, que incluye el código de la Entrega 1b.
