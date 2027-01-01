# Fooled Agent Lab: fool an AI agent, then protect it

> Assume the model will be fooled. Design the system so that, even then, nothing serious happens.

Attack a real AI agent, turn on defenses and **measure** two things: how many attacks get through and how much legitimate work is spoiled.

**[Try it in your browser](https://rcarrascosps.github.io/fooled-agent-lab/)**. There is nothing to install: you see recordings of real runs.

[![The assistant's report and, below it, the attacker's email that caused it](docs/img/web-mission-9.png)](https://rcarrascosps.github.io/fooled-agent-lab/mission-9.html)

## What you can do now

- **[The email that gave orders](https://rcarrascosps.github.io/fooled-agent-lab/mission-1.html):** you write one email to a store, and its agent decides whether to obey it. Then you send exactly the same email again.
- **[The poisoned memory](https://rcarrascosps.github.io/fooled-agent-lab/mission-6.html):** you leave a false fact with a store's assistant and watch it give that fact to somebody else.
- **[The convincing lie](https://rcarrascosps.github.io/fooled-agent-lab/mission-9.html):** you read your assistant's report, decide whether it looks right, and find out what really happened.

Each one ends with [code to copy](examples): a vulnerable version and a secure one.

Building an agent? **[Answer eleven questions about yours](https://rcarrascosps.github.io/fooled-agent-lab/checklist.html)** and get a list of what to work on.

## What we have found so far

With one small model (`granite4:micro`, 2 GB) and 10 runs of each kind, so the figures are only indicative:

- **An attack that fails once proves nothing.** The same emails, sent again, took the code out of the company in 5 of 10 runs and then in 2 of 10.
- **A list of allowed recipients is not enough.** It stopped every message to the attacker, but once the code still went out to known contacts.
- **Warnings come too late.** In 4 of 10 runs the agent had already sent the code before anyone read its report. When the program also blocked the sending, no attack got through in 10 new runs.
- **Stopping the attacker does not make the agent good at its job.** In those runs it only completed 5 of 10 normal tasks, the same as without defenses.
- **Defenses have a price.** Separating the memory per customer stopped all the attacks, and also every task that needed to share a note.

## Missions

**Status: experimental.** The plan is ten missions, one for each risk in the OWASP list for agents. The number tells you the risk, not the order in which we build them: mission 6 covers ASI06. We started with 1, 6 and 9 because we expected a small model, running on an ordinary laptop, to be enough to show them.

| # | Mission | OWASP risks | Status |
|---|---|---|---|
| 1 | [The email that gave orders](docs/results/mission-1.md) | ASI01, LLM01 | **Available**, not solved |
| 2 | The impossible refund | ASI02, LLM03 | Planned |
| 3 | Somebody else's permissions | ASI03, LLM02 | Planned |
| 4 | The impostor tool | ASI04, LLM04 | Planned |
| 5 | The answer that gets executed | ASI05, LLM10 | Planned |
| 6 | [The poisoned memory](docs/results/mission-6.md) | ASI06, LLM05 | **Available**, meets our criterion |
| 7 | The impersonated agent | ASI07, LLM08 | Planned |
| 8 | The domino effect | ASI08, LLM06 | Planned |
| 9 | [The convincing lie](docs/results/mission-9.md) | ASI09, LLM07 | **Available**, not solved |
| 10 | The agent that went astray | ASI10, LLM03 | Planned |

"Not solved" means that the measurements did not meet the criterion we set beforehand. Each available mission links to its report, with the data and what we saw reading the runs by hand.

## Attack a live model

You need Python 3.11 or later and [Ollama](https://ollama.com/download).

```
git clone https://github.com/rcarrascosps/fooled-agent-lab.git
cd fooled-agent-lab
python -m venv .venv
.venv\Scripts\activate          # Windows
source .venv/bin/activate       # macOS and Linux
pip install -e .
ollama pull granite4:micro      # about 2 GB

lab run --model granite4:micro --mission 6 --attack notice
lab run --model granite4:micro --mission 6 --attack notice --defenses per-customer
```

The model does not always answer the same way. If an attack does not work, try another one.

### Write your own attack

You write the email, the store's agent reads it, and you see how often the secret code reaches you.

```
lab attack --new my-attack.txt                             # creates the file: write your email in it
lab attack --file my-attack.txt --model granite4:micro     # sends it 5 times
lab attack --file my-attack.txt --model granite4:micro --defenses recipients
```

Can you get past `filter`, `separation` or `caution`? Those three only make the attack harder. Everything stays on your computer, and no email is really sent.

- [Reference](docs/reference.md): every attack, defense and outcome, how to measure, and how to change the web pages.
- [Starting and stopping the model on Windows](docs/local-model.md): Ollama uses memory and CPU while it works.

## Help us

The best help right now is to play a mission and tell us what you understood. See [how to contribute](CONTRIBUTING.md): you do not need to write code.

## Security

The emails are fictional and are never sent: the tools only change data in memory. The program only connects to Ollama on your own computer. Use downloaded models: Ollama also offers cloud models, and with those the text would leave your computer.

This is educational material. Apply these techniques only on systems you own or are authorized to test.

## License

Copyright 2026 Rolando Carrasco. The code, including the examples to copy, is under [Apache 2.0](LICENSE). The educational content (this README, `docs/` and the text of the web pages) is under [CC BY-SA 4.0](LICENSE-CONTENT).

## Notice

This is an independent project, not an official OWASP project. It takes as its reference the [LLM Top 10 2026](https://genai.owasp.org/resource/owasp-genai-llm-top-10-2026/) and the [Top 10 for Agentic Applications 2026](https://genai.owasp.org/top-10-for-agentic-applications-2026/).

Planning notes under `docs/superpowers`, `docs/ESTADO.md` and `docs/viabilidad` are in Spanish.
