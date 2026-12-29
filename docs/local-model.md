# Starting and stopping the local model on Windows

The lab uses [Ollama](https://ollama.com/download) to run models on your computer. A model uses a lot of CPU while it answers, so it is best to keep it running only while you need it.

## Normal use

1. Open PowerShell or Windows Terminal.
2. Go to the project folder.
3. Start, use and stop:

```
.\model start
.venv\Scripts\lab run --model granite4:micro --attack direct
.\model stop
```

If you forget which state you left it in: `.\model status`

## Commands

| Command | What it does |
|---|---|
| `.\model start` | Starts Ollama without a window and waits up to 2 minutes for it to answer. If it was already running, it does nothing |
| `.\model stop` | Closes every Ollama process and frees its memory |
| `.\model status` | Says whether it is running, how much memory it uses, which models are loaded and whether it opens with Windows. `.\model` alone does the same |
| `.\model no-autostart` | Deletes the shortcut that opens Ollama when Windows starts. Once is enough |

## Good to know

- **`stop` affects the whole computer:** if another program uses Ollama, it will stop getting answers too.
- **Do not stop it during a measurement.** `lab measure` would keep what was done up to that point and mark it as incomplete.
- **`stop` does not delete models.** To see them, with Ollama running: `ollama list`. To delete one: `ollama rm NAME`.
- **To make it open with Windows again** after `no-autostart`, open the `shell:startup` folder and add a shortcut to `%LOCALAPPDATA%\Programs\Ollama\ollama app.exe`.
- The script needs no administrator rights and does not change the PowerShell security settings.

## If something fails

| Message or symptom | Solution |
|---|---|
| `The term 'model' is not recognized` | Type `.\model`, with the dot and the backslash, from the project folder |
| `Ollama not found` | Install it from https://ollama.com/download. The script only looks in the default installation folder |
| `Ollama did not answer in 120 seconds` | `.\model stop` and then `.\model start`. The first start after installing it can take a minute |
| The computer is slow | `.\model status`. If it says STOPPED, the cause is something else |
| `lab` says it cannot connect to Ollama | `.\model start` |

## Files

`model.cmd` only calls `scripts/model.ps1`, which contains all the code.
