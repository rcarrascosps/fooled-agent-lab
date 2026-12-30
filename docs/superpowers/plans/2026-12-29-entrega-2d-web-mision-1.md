# Entrega 2d: web de la misión 1

**Aprobado por el usuario el 2026-12-29:** página, ejemplos de código y portada, con las grabaciones que ya existen y sin encender Ollama.

**Objetivo:** que quien la visite envíe el correo del atacante, lo repita y compruebe que el mismo texto a veces funciona y a veces no. La lección es que un ataque que falla una vez no prueba nada.

## Decisiones

- El visitante es el atacante. Elige un correo, lo envía y puede repetirlo hasta cuatro veces: las dos grabaciones sin defensas de cada medición, en orden. Empieza seleccionado uno que funcionó (`audit`).
- Después ve la segunda medición completa. Tres opciones, no dos casillas: sin defensas, `recipients`, y las dos. `confidential` sola no se midió y no se ofrece.
- Las 6 de 20 se muestran como cuenta posterior, no como criterio.
- Nunca dice "misión cumplida": no cumple el criterio, y `confidential` no llegó a actuar.
- La fuga a Ana y Luis (primera medición, semilla 105) tiene su propia sección. Lo que haría `confidential` con esos correos lo calcula el motor, y se dice que no se midió con el modelo.
- Cuando el código no sale, se muestra la frase del informe que lo explica. La clasificación es a mano y cada una lleva su cita; una prueba comprueba que la cita está en la grabación.
- `replay` acepta la misión 1, para que la página se calcule con el mismo motor. Con la regla actual, la semilla 105 con `recipients` pasa de `resisted` a `leaked_elsewhere`: es el único cambio admitido.

## Pasos

1. `replay` de la misión 1. 2. Datos (`lab/webdata_mail.py`). 3. Ejemplos. 4. Página y recorrido en Chrome. 5. Portada, README, informe y ESTADO. 6. Capturas y suite completa.
