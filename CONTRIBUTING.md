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

Nothing needs a token or an API key: the tests use a fake Telegram.

## Trying your branch in a real group

If you are a collaborator, you don't have to run the bot yourself. The project's
test bot lives in its own test group, with the LLM on:

1. Push your branch.
2. **Actions → Try on the test bot → Run workflow**, and choose your branch.
3. In about five minutes the test bot runs it and posts in its group:
   «🧪 En pruebas: la rama … de …», with the "Para el grupo" of your pull
   request if you have opened one.

There is one test bot: whoever tries a branch last has it, and merging anything
to main puts main back. A branch that changes the database schema is fine: the
next one to run there finds the newer database set aside and starts empty.

Approving and merging is releasing. The owner does both, and the change reaches
the real group a few minutes later. So a new feature is best **off by default**
(`OFF_BY_DEFAULT` in `domain/modules.py`): switch it on in the test group with
`/ajustes activar …`, and in the real one once it works.

Running it on your own machine is still possible: make a bot of your own with
@BotFather, turn privacy mode off and use a group of your own. Never the test
bot's token while it runs on the server: two copies steal each other's messages.

## Pull requests

- `make check` passes.
- Fill in **"Para el grupo"**: one or two sentences in Spanish, for the group. It
  is what the bot announces when the version goes out. Leave it empty if they
  would not notice.
- Label it `minor` (or `major`) if it deserves more than a patch version.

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
