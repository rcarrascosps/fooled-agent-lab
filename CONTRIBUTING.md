# Contributing

You do not need to write code to help. The most useful things right now:

- **Tell us what you understood.** Play a mission and open an issue with what you learned and where you got lost.
- **Try it on your device.** We have tested in Chrome and Edge. We still need Firefox, Safari, real phones and screen readers.
- **Measure another model.** Follow the [reference](docs/reference.md), and attach the JSON that `lab measure` creates. Failed defenses are just as interesting.
- **Propose a mission.** There is [a form](https://github.com/rcarrascosps/fooled-agent-lab/issues/new?template=mission.yml) for it.

## Rules for a measurement

1. Write down the criterion before measuring, and do not change it afterwards.
2. Publish the result even if it is bad. Do not repeat with other seeds until you get a good one.
3. Read the runs by hand: the rule can miss things.
4. Say what the measurement does not prove.

## Changing the code

```
pip install -e ".[dev]"
pytest
```

The tests do not need Ollama. If you edit the templates in `web/`, run `python scripts/build_web.py`, because the pages are generated.

## Safety

Everything must be fictional: people, companies, addresses (use `.example`) and secrets. The tools never act outside memory. We do not accept attacks aimed at real products or people.

Contributions are published under the [licenses of the project](README.md#license).
