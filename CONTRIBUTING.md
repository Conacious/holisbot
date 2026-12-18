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

Agents and newcomers: read [AGENTS.md](AGENTS.md) first, the short version of
everything below.

```bash
make install     # needs uv; it brings Python 3.15
make check       # private data, lint, types and tests: what CI runs
```

Nothing needs a token or an API key: the tests use a fake Telegram.

## Who does what

| | Collaborators | The owner |
|---|---|---|
| Open branches and pull requests | yes | yes |
| Put a branch on the test bot | yes | yes |
| Use admin commands in the test group | once the owner adds their Telegram id | yes |
| Approve and merge to main, which releases | no | yes |
| Push `deploy` or `v*` tags | no: only CI, with the deploy key | no: only CI |
| The cluster, its secrets, GitHub settings | no | yes |

Pull requests can only be opened by collaborators. To become one, ask the owner.

## Trying your branch in a real group

You don't have to run the bot yourself. The project's test bot lives in its own
test group, with the LLM on:

1. Push your branch.
2. **Actions → Try on the test bot → Run workflow**, choosing your branch. From a
   terminal: `gh workflow run try.yml --ref <branch>`.
3. In about five minutes the test bot runs it and posts in its group:
   «🧪 En pruebas: la rama … de …», with the "Para el grupo" of your pull
   request if you have opened one. Check it worked with
   `gh run list --workflow try.yml --limit 1`.

There is one test bot: whoever tries a branch last has it, and merging anything
to main puts main back. A branch that changes the database schema is fine: the
next one to run there finds the newer database set aside and starts empty.

To use `/ajustes`, `/frases`, `/estado` or `/logs` there, send the owner your
Telegram id (@userinfobot tells you), privately: never in the repository.

Running it on your own machine is still possible: make a bot of your own with
@BotFather, turn privacy mode off, use a group of your own and fill in `.env`
(see the README). Never the test bot's token while it runs on the server: two
copies steal each other's messages.

## Pull requests and releases

- `make check` passes. CI runs it again, builds the image for amd64 and arm64,
  and, when `deploy/` changes, installs everything on a throwaway k3s.
- Fill in **"Para el grupo"**: one or two sentences in Spanish, for the group. It
  is what the bot announces when the version goes out. Leave it empty if they
  would not notice: it then counts as a change "por dentro".
- Label it `minor` (or `major`) if it deserves more than a patch version.
- The owner approves and merges. **Merging is releasing**: CI tags the next
  version, writes the release page, and deploys the same image to the test bot
  and to production; the bot announces it a few minutes later. So a new feature
  is best **off by default** (`OFF_BY_DEFAULT` in `domain/modules.py`): switch it
  on in the test group with `/ajustes activar …`, and in the real one once it
  works.
- Add a line to `CHANGELOG.md`, in Spanish, under "Sin publicar".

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
| `README.md`, `CHANGELOG.md` | the command table, and a line for the group |
| `tests/` | above all, what must never happen |

If it has a number a group may want to change, add it to `Rule` in
`domain/house.py`. If it has texts a group may want to add to, to `LineKind`.

If it posts something every evening, it is a section of the daily edition:
register it in `handlers/edition.py` (see `PlantSection` in `services/plants.py`).
If it pays coins, use `CoinRepository.reward` with a `ref` that makes it pay once.

If it stores something, add a `schema_vN.sql` that can run twice, its step in
`db/migrations.py`, and the table in `domain/ownership.py`. That is how `/forget`
and retention find it, and a test fails if you forget.

## Licence

GPL-3.0, like the rest: see [LICENSE](LICENSE) and [NOTICE.md](NOTICE.md).
