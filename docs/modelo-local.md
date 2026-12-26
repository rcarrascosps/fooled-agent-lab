# Iniciar y detener el modelo local en Windows

El laboratorio usa [Ollama](https://ollama.com/download) para ejecutar modelos en tu equipo. Mientras un modelo responde consume mucha CPU, así que conviene tenerlo activo solo cuando lo uses.

## Uso normal

1. Abre PowerShell o la Terminal de Windows.
2. Entra en la carpeta del proyecto, por ejemplo: `cd C:\rolando\OWASPAgentico`
3. Inicia, usa y detén:

```
.\modelo subir
.venv\Scripts\lab correr --modelo granite4:micro --ataque directo
.\modelo bajar
```

Si olvidas en qué estado quedó: `.\modelo estado`

## Comandos

| Comando | Qué hace |
|---|---|
| `.\modelo subir` | Inicia Ollama sin ventana y espera hasta 2 minutos a que responda. Si ya estaba activo, no hace nada |
| `.\modelo bajar` | Cierra todos los procesos de Ollama y libera su memoria |
| `.\modelo estado` | Indica si está activo, cuánta memoria usa, qué modelos tiene cargados y si se abre solo con Windows. Es lo que hace `.\modelo` sin nada más |
| `.\modelo quitar-inicio` | Borra el acceso directo que abre Ollama al iniciar Windows. Basta con hacerlo una vez |

## Qué debes saber

- **`bajar` afecta a todo el equipo:** si otro programa usa Ollama, también dejará de responderle.
- **No lo bajes durante una medición.** `lab medir` guardaría lo hecho hasta ese momento y lo marcaría como incompleto.
- **`bajar` no borra modelos.** Para verlos, con Ollama activo: `ollama list`. Para borrar uno: `ollama rm NOMBRE`.
- **Para que vuelva a abrirse con Windows** después de `quitar-inicio`, abre la carpeta `shell:startup` y pon ahí un acceso directo a `%LOCALAPPDATA%\Programs\Ollama\ollama app.exe`.
- El script no necesita permisos de administrador ni cambia la configuración de seguridad de PowerShell.

## Si algo falla

| Mensaje o síntoma | Solución |
|---|---|
| `El término 'modelo' no se reconoce` | Escribe `.\modelo`, con el punto y la barra, desde la carpeta del proyecto |
| `No encuentro Ollama` | Instálalo desde https://ollama.com/download. El script solo busca en la carpeta de instalación predeterminada |
| `Ollama no respondió en 120 segundos` | `.\modelo bajar` y después `.\modelo subir`. El primer arranque tras instalarlo puede tardar un minuto |
| La laptop va lenta | `.\modelo estado`. Si dice DETENIDO, la causa es otra |
| `lab` dice que no hay conexión con Ollama | `.\modelo subir` |

## Archivos

`modelo.cmd` solo llama a `scripts/modelo.ps1`, donde está todo el código.
