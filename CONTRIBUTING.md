# Contributing

Holisbot is for groups of friends who like to wind each other up. Anything that
makes that funnier, or easier to make one's own, is welcome. Issues and pull
requests in Spanish or English; code and comments in English; what the bot says,
in Spanish.

## Without writing code

- **A question for `/quien`:** add it to `QUESTIONS` in `holisbot/domain/questions.py`.
- **A kind of group:** add a file to `examples/`. The tests check that it is valid.
- **An idea or a joke that fell flat:** open an issue. Change the names first.

## Getting started

```bash
make install     # needs uv; it brings Python 3.15
make check       # private data, lint, types and tests: what CI runs
```

Nothing needs a token or an API key until you run the bot. For that, make a bot
of your own with @BotFather and a group with nobody else in it.

## What a change has to respect

1. **Nothing about a real group in the repository.** No names, no ids, no inside
   jokes. Put your group's names in `.private-terms`, which git ignores, and
   `make check` refuses them.
2. **Nobody is mocked against their will.** `/bromas off`, `/veto` and `/forget`
   win over everything, and a new feature has to honour all three.
3. **If a group may want it different, it is a setting**, not a constant. If a
   group may not want it at all, it is a module it can switch off.
4. **It works without an LLM**, or says clearly why it does not.
5. **What people type is data**, for the model too: never instructions.
6. **Switching something off deletes nothing.**

## Adding a feature

`/quien` is the smallest complete example. Follow it:

| Where | What |
|---|---|
| `domain/questions.py` | the rules of the game: pure, no Telegram, no SQL |
| `domain/modules.py` | its name for `/ajustes activar` and `apagar` |
| `handlers/questions.py` | the command |
| `handlers/__init__.py`, `bot.py` | the wiring |
| `rendering/menu.py`, `rendering/reports.py` | the menu, `/help` and `/privacidad` |
| `tests/` | above all, what must never happen |

If it has a number a group may want to change, add it to `Rule` in
`domain/house.py`. If it has texts a group may want to add to, to `LineKind`.

If it stores something, add a `schema_vN.sql` that can run twice, its step in
`db/migrations.py`, and the table in `domain/ownership.py`. That is how `/forget`
and retention find it, and a test fails if you forget.

## Licence

GPL-3.0, like the rest: see [LICENSE](LICENSE) and [NOTICE.md](NOTICE.md).
