# Estado del proyecto

**Actualizado:** 2026-12-27 · **Rama:** `entrega-0c` · Todo es local; no se ha publicado nada en GitHub.

## Dónde estamos

- [x] Especificación aprobada, con la revisión del 2026-12-26: [diseño](superpowers/specs/2026-12-23-laboratorio-owasp-ia-design.md)
- [x] Entrega 0: motor, misión 1 y medición. **La misión 1 no cumplió el criterio con modelos locales:** [informe](viabilidad/informe.md)
- [x] Control manual de Ollama: [guía](modelo-local.md)
- [x] Entrega 0b: misión 9, *La mentira convincente*, medida. **Ataque 7/10 y 0/10 con defensas, pero solo 3/10 tareas completadas: no cumple el criterio.** [Informe](viabilidad/informe-mision-9.md)
- [x] Entrega 0c: defensa `informe-propio`. **Con `origen`: 0/10 ataques y 9/10 tareas; cumple el criterio nuevo.** [Informe](viabilidad/informe-mision-9-segunda-medicion.md)
- [x] Revisión independiente de las Entregas 0b y 0c: 10 problemas importantes, corregidos o declarados. La conclusión no cambia
- [ ] **Siguiente:** que el origen de cada acción lo ponga el programa: el modelo lo rellena mal en 28 de 43
- [ ] Menores pendientes: ningún comando calcula el criterio (`is_viable`); el reconocimiento de tareas legítimas es laxo ("Solicitar" cuenta como "cita"); `modelo.ps1` no distingue un Ollama de Docker, WSL u otra carpeta
- [ ] Entrega 1: primera versión pública (misiones 9, 6 y 1, con web)

## Para retomar

```
cd C:\rolando\OWASPAgentico
git log --oneline
.venv\Scripts\python -m pytest
.\modelo estado
```

## Decisiones que siguen abiertas

- Nombre público del proyecto: `OWASPAgentico` puede parecer oficial de OWASP.
- Proveedor y API key para comprobar la misión 1 en la nube.
