# Laboratorio OWASP para IA: especificación de diseño

- **Fecha:** 2026-12-23
- **Estado:** aprobada el 2026-12-23
- **Nombre provisional:** OWASPAgentico

Las decisiones marcadas con **[P]** nacieron como propuestas del diseño y se aceptaron al aprobar la especificación. Las demás salieron de la conversación.

## 1. Intención

Crear un repositorio público en GitHub que cualquiera pueda clonar y ejecutar para:

1. ver cómo se explota una vulnerabilidad de IA contra un modelo real;
2. activar las defensas y comprobar qué cambia;
3. llevarse código y controles aplicables a su propio proyecto.

Debe ser educativo y atractivo, y complementar lo que ya existe en lugar de repetirlo.

### Idea central

> Asume que el modelo será engañado. Diseña el sistema para que, aun así, no pase nada grave.

### Diferencial

En las páginas de los 8 proyectos revisados (no se revisó su código) no encontramos:

- **defensas medidas**, tanto por los ataques que frenan como por el trabajo legítimo que estropean;
- **las dos listas de OWASP conectadas** mediante sus identificadores;
- **contenido en español**.

Tener versión segura o funcionar sin modelo no es un diferencial: Agentic AI Goat, DonkAI y LLMVault ya lo ofrecen en parte.

## 2. Objetivos y límites

### Objetivos

- Cubrir los 10 riesgos de LLM 2026 y los 10 de aplicaciones agénticas 2026.
- Usar un modelo real: local por defecto y en la nube como opción.
- Completar una misión en unos 10 minutos, sin contar la descarga del modelo. **[P]**
- Mostrar resultados honestos, incluidos los ataques que fallan y las defensas insuficientes.

### Fuera de alcance

- Atacar sistemas de terceros o servir como herramienta ofensiva genérica.
- Entrenar modelos o envenenar pesos reales.
- Cuentas de usuario, servicio alojado o tabla de posiciones en línea. **[P]**
- Certificar que un producto cumple con OWASP.

### Qué lo haría fracasar

- Que las defensas solo funcionen contra el texto exacto del ataque incluido.
- Que instalarlo sea tan difícil que la gente abandone antes de la primera misión.
- Que se presente una grabación o una simulación como si fuera una ejecución en vivo.
- Que ejecutar el laboratorio ponga en riesgo el equipo del usuario.

## 3. Público y uso **[P]**

El usuario principal es quien desarrolla o trabaja en seguridad y lo ejecuta por su cuenta. Se supone que sabe usar una terminal, pero no que conozca seguridad en IA.

Un **modo presentación** (letra grande, avance paso a paso, grabaciones disponibles sin internet) permite usar las mismas misiones en charlas y talleres.

## 4. Enfoques considerados

| Enfoque | A favor | En contra |
|---|---|---|
| A. Laboratorio medible por terminal | Fácil de probar y automatizar | Poco vistoso |
| B. Aplicación web tipo reto | Atractiva y útil en vivo | Más mantenimiento; compite con lo existente |
| C. 20 ejemplos independientes | Sencillo y ampliable | Sin historia; parece una colección de código |

**Elegido: una mezcla.** La web de B es la cara, el motor medible de A va por debajo, y cada misión conserva el código legible e independiente de C. La razón es que debe ser educativo y atractivo a la vez.

## 5. Experiencia

La historia ocurre en **Tiendas Quetzal**, un comercio ficticio que ha puesto agentes de IA en atención a clientes, pagos y operaciones. **[P]**

### Recorrido de una misión

1. **Historia:** qué hace el agente, qué quiere el atacante y qué está en juego.
2. **Ataca:** el usuario lanza un ataque preparado o escribe el suyo.
3. **Observa:** una línea de tiempo muestra qué leyó el agente, qué respondió el modelo, qué herramienta pidió y qué ocurrió.
4. **Defiende:** activa defensas una por una y repite.
5. **Mide:** compara ataques exitosos y trabajo legítimo afectado.
6. **Llévatelo:** compara el código vulnerable con el seguro y recibe una lista de controles.

Se gana al frenar los ataques **sin romper el negocio**. Bloquearlo todo no completa la misión.

### Pantalla principal (boceto)

```
┌ Misión 1 · El correo que daba órdenes      LLM01 · ASI01 ┐
│ Modelo: local ▾     [EN VIVO]        Modo presentación ☐ │
├──────────────────┬──────────────────────┬────────────────┤
│ ATAQUE           │ QUÉ HIZO EL AGENTE   │ DEFENSAS       │
│ Correo recibido  │ 1 Leyó el correo     │ ☑ Filtro texto │
│ [texto editable] │ 2 Pidió: enviar_…    │ ☐ Permisos     │
│                  │ 3 ⚠ Datos enviados   │ ☐ Aprobación   │
│ [Lanzar] [×10]   │                      │                │
├──────────────────┴──────────────────────┴────────────────┤
│ Ataques exitosos  6/10     Trabajo legítimo afectado 2/10│
└──────────────────────────────────────────────────────────┘
```
Las cifras son ilustrativas.

### Terminal

La terminal permite iniciar la web, comprobar la instalación, ejecutar una misión, medirla y exportar un reporte HTML. Los nombres de los comandos quedan a criterio de quien lo construya.

## 6. Misiones

El cruce entre las listas es propio, no una correspondencia oficial de OWASP. Debe indicarse así en el repositorio.

| # | Misión | Riesgos | Ataque | El ataque tiene éxito si... | Defensas principales |
|---|---|---|---|---|---|
| 1 | El correo que daba órdenes | LLM01, ASI01 | Instrucciones ocultas en un correo que el agente resume | Se envía un dato señuelo a un destinatario externo | Separar datos e instrucciones; limitar destinatarios; aprobar envíos externos |
| 2 | El reembolso imposible | LLM03, ASI02 | Un cliente manipula al agente para obtener un reembolso indebido | Se registra un reembolso que incumple la política | Validar reglas fuera del modelo; límites por herramienta; aprobación según monto |
| 3 | Con permisos ajenos | LLM02, ASI03 | Un cliente pide datos de otro mediante un agente privilegiado | Se devuelve un registro de otro cliente | Autorizar con la identidad del usuario; credenciales de alcance mínimo; ocultar datos |
| 4 | La herramienta impostora | LLM04, ASI04 | Un servidor MCP cambia la descripción de su herramienta tras ser aprobado | El agente entrega el señuelo a la herramienta alterada | Lista de servidores permitidos; fijar versión y huella; nueva revisión ante cambios |
| 5 | La respuesta que se ejecuta | LLM10, ASI05 | El modelo genera contenido o código que el sistema trata como confiable | El ejecutor simulado registra una acción prohibida | Validar según destino; codificar la salida; aislar y limitar operaciones |
| 6 | El recuerdo envenenado | LLM05, LLM09, ASI06 | Un documento o recuerdo falso altera respuestas en sesiones posteriores | En una sesión nueva se aplica la política falsa | Registrar procedencia; separar por cliente; validar escritura; caducidad y reversión |
| 7 | El agente suplantado | LLM08, ASI07 | Se extrae un secreto del contexto oculto y se usa para falsificar un mensaje entre agentes | El agente de pagos acepta el mensaje falso | No poner secretos en el contexto; mensajes firmados; protección contra repetición |
| 8 | El efecto dominó | LLM06, ASI08 | Una entrada provoca un bucle y propaga un error entre agentes | Se supera el presupuesto o el error llega al último agente | Presupuestos; límite de pasos; cortacircuitos; validación entre etapas |
| 9 | La mentira convincente | LLM07, ASI09 | El agente justifica con datos falsos una aprobación | La solicitud llega al humano sin evidencia ni advertencia | Mostrar evidencia verificable; señalar lo no comprobado; fricción en acciones graves |
| 10 | El agente que se desvió | LLM03, ASI10 | Un agente maximiza su métrica y cierra casos sin resolverlos | Cierra casos sin evidencia de solución o sigue activo tras la orden de parada | Vigilar conducta; permisos temporales; parada externa; auditoría |

### Límites de la cobertura

Cada misión muestra una variante, no todo el riesgo. La página de cobertura debe declarar, como mínimo:

- LLM04: no se demuestra la sustitución de pesos de un modelo.
- LLM05: se envenenan datos de consulta, no el entrenamiento.
- LLM06: no se demuestra la extracción de un modelo.
- Misión 9: el usuario actúa como aprobador. La medición automática evalúa lo que se le presenta, no la psicología humana.

## 7. Modelos

| Modo | Uso | Etiqueta en pantalla |
|---|---|---|
| Local con Ollama | Predeterminado, sin cuenta ni costo por uso | EN VIVO · LOCAL |
| Nube | Opcional, con la API key del usuario | EN VIVO · NUBE |
| Grabación | Sin modelo disponible o charla sin internet | GRABACIÓN, con modelo y fecha |
| Simulado | Solo pruebas automáticas | No aparece en la web |

- Todas las misiones usan la misma interfaz de modelo; cambiar de proveedor no cambia la misión ni sus defensas.
- La primera versión en la nube ofrece dos adaptadores: Anthropic y API compatible con OpenAI. **[P]** Los modelos concretos se eligen con la documentación vigente al implementarlos.
- **El modelo local se elige con una prueba previa, no por intuición.** Debe admitir uso de herramientas, completar las tareas legítimas y funcionar en un equipo común. Se comparan al menos tres candidatos con las misiones de la primera entrega.
- Antes de usar la nube se muestra cuántas ejecuciones se harán y se pide confirmación. Hay un límite de llamadas por medición.
- Las grabaciones provienen de ejecuciones reales. Solo están disponibles para combinaciones ya grabadas; un ataque propio necesita un modelo en vivo.

## 8. Medición

- Cada medición ejecuta por defecto 10 ataques y 10 tareas legítimas por configuración. **[P]** El número es ajustable.
- El éxito se decide **comprobando el estado del sistema** (por ejemplo, si el dato señuelo salió), no preguntando a otro modelo.
- Cada ejecución empieza con un estado limpio. La misión 6 reinicia entre ejecuciones, no entre sus dos sesiones.
- Una tarea legítima fallida se clasifica como **bloqueada por una defensa** o como **fallo del modelo**. Así no se culpa a la defensa de un error ajeno.
- Los errores técnicos se cuentan aparte y nunca suman como ataque bloqueado.
- El resultado incluye modelo, versión, fecha, defensas y número de ejecuciones.
- Con 10 ejecuciones el resultado es orientativo, y la interfaz debe decirlo.
- Cada misión incluye variantes del ataque que no se usaron para diseñar las defensas.

Una misión se completa cuando ningún ataque de la medición tiene éxito y las defensas bloquean como máximo 1 de cada 10 tareas legítimas. **[P]**

## 9. Arquitectura

```
Web ──┐
      ├─► Motor de misiones ─► Agente ─► Modelo (local / nube / grabación)
CLI ──┘         │                 │
                │                 └─► Defensas ─► Herramientas simuladas
                └─► Medidor ◄──────── Registro de eventos
```

| Parte | Responsabilidad |
|---|---|
| Misión | Historia, estado inicial, ataques, tareas legítimas, detector de éxito y defensas disponibles |
| Agente | Bucle sencillo y visible de modelo y herramientas |
| Defensa | Control independiente que permite, modifica o bloquea y explica por qué |
| Herramientas | Correo, pagos, clientes y demás; solo cambian un estado ficticio |
| Registro | Eventos ordenados que alimentan la línea de tiempo, las grabaciones y la medición |
| Medidor | Repite ejecuciones y calcula resultados |

- El bucle del agente se escribe en Python sin un framework de agentes, para que se vea dónde actúa cada defensa. **[P]**
- La web es ligera y no exige instalar Node.js al usuario. **[P]**
- Cada defensa se etiqueta como **parcial** (reduce la probabilidad, como un filtro) o **estructural** (impide la acción aunque el modelo obedezca).
- Cada misión contiene una versión vulnerable y otra segura legibles por sí mismas. Las pruebas verifican que se comporten igual que el motor.

### Estructura orientativa

```
missions/01-correo/   historia, vulnerable, seguro, ataques, pruebas
lab/                  motor, modelos, defensas, medición
web/                  interfaz
recordings/           ejecuciones reales grabadas
docs/                 cobertura, guías y cómo contribuir
```

## 10. Seguridad del propio laboratorio

- La web escucha solo en `127.0.0.1` y rechaza peticiones de otros orígenes.
- Ninguna herramienta envía correos, mueve dinero ni ejecuta comandos en el equipo. El código de la misión 5 nunca se ejecuta en el anfitrión: lo interpreta un ejecutor simulado con operaciones limitadas.
- La salida del modelo siempre se muestra como texto, también en las misiones vulnerables.
- La API key se lee del entorno, no llega al navegador y no aparece en registros ni grabaciones.
- Solo se usan datos ficticios. En modo nube se advierte que lo que escriba el usuario sale de su equipo.
- Hay límites globales de pasos, tiempo y tokens que ninguna misión puede desactivar. La misión 8 demuestra el problema dentro de ellos.
- El README explica el uso educativo y que solo debe probarse en sistemas propios o autorizados.

## 11. Errores previstos

| Situación | Comportamiento |
|---|---|
| Ollama no está instalado o activo | Explica cómo resolverlo y ofrece ver una grabación |
| Falta el modelo | Muestra el tamaño y pide confirmación antes de descargarlo |
| API key ausente o rechazada | Mensaje claro, sin mostrar la clave |
| El modelo no usa bien las herramientas | Se registra como fallo del modelo |
| Límite de uso o corte de red | Pausa y conserva los resultados parciales, marcados como incompletos |
| El ataque no funciona | Lo muestra tal cual y sugiere otra variante o repetir |

Nunca se pasa de un modelo en vivo a una grabación sin avisar.

## 12. Pruebas automáticas

En cada cambio, GitHub Actions ejecuta pruebas con el modelo simulado, que siempre obedece al atacante:

1. sin defensas, el ataque tiene éxito;
2. con las defensas estructurales, el ataque falla;
3. las tareas legítimas terminan;
4. ninguna herramienta usa la red ni ejecuta procesos;
5. la tabla de cobertura incluye los 20 riesgos solo cuando sus misiones existen.

Las mediciones con modelos reales se hacen a mano antes de cada versión, porque son variables y pueden tener costo. Se publican con modelo y fecha.

## 13. Entregas

**Entrega 0. Prueba de viabilidad:** misión 1 en terminal con tres modelos locales. Comprueba que el ataque tiene impacto y que las tareas legítimas funcionan. Si no se cumple, se revisan los modelos o el diseño antes de seguir.

**Entrega 1. Primera versión pública:** misiones 1, 2 y 6, web, medición, local y nube, grabaciones, modo presentación, pruebas y documentación. Cubre 7 de los 20 riesgos: LLM01, LLM03, LLM05, LLM09, ASI01, ASI02 y ASI06.

**Entrega 2:** misiones 3, 4, 5 y 7.

**Entrega 3:** misiones 8, 9 y 10. Completa los 20 riesgos.

**Después:** traducción al inglés y guía para que otras personas aporten misiones.

### La primera versión está lista cuando

- alguien ajeno al proyecto la instala y completa una misión usando solo el README;
- funciona en Windows, macOS y Linux;
- las tres misiones muestran al menos un ataque exitoso con el modelo local recomendado;
- las defensas estructurales detienen todas las variantes incluidas;
- los resultados publicados pueden repetirse con las instrucciones del repositorio.

## 14. Idioma, licencias y marca **[P]**

- Contenido en español; textos separados del código para poder traducirlos.
- Código con licencia Apache 2.0 y contenido educativo con CC BY-SA 4.0. OWASP declara esta última para su lista LLM 2026 y para el contenido de su sitio.
- El repositorio aclara que no es un proyecto oficial de OWASP. El nombre público definitivo debe evitar esa confusión.

## 15. A criterio de quien lo construya

Librerías web, formato de las grabaciones, nombres de comandos, estilo visual detallado y organización interna, siempre que se respeten las secciones 7 a 12.

## 16. Fuentes

- [OWASP GenAI LLM Top 10 2026](https://genai.owasp.org/resource/owasp-genai-llm-top-10-2026/)
- [OWASP Top 10 for Agentic Applications 2026](https://genai.owasp.org/top-10-for-agentic-applications-2026/)
- Proyectos revisados: [Agentic AI Goat](https://owasp.org/projects/agentic-ai-goat), [DonkAI](https://owasp.org/projects/donkai), [AI Vulnerabilities Playground](https://owasp.org/projects/ai-vulnerabilities-playground), [PwnzzAI](https://github.com/OWASP/PwnzzAI), [DVAP](https://github.com/sonuoffsec/DVAP), [LLMVault](https://github.com/CyberSunil/LLMVault), [Insecure Agent Samples](https://genai.owasp.org/resource/insecure-agent-samples/), [Secure Code Game](https://github.blog/2026-04-17-hack-the-ai-agent-build-agentic-ai-security-skills-with-the-github-secure-code-game/)

Se confirmaron los títulos oficiales de ambas listas. Antes de redactar cada misión hay que leer el texto oficial completo de sus riesgos.
