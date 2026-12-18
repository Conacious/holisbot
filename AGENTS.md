# Working on Holisbot

Read this first if you are an agent or a new collaborator. Details are in the
documents it points to.

Holisbot is a Telegram bot in Spanish for a group of friends who wind each other
up: statistics, LLM-judged games, a coin economy, plants, duels, plans. Each group
makes it its own from Telegram. Python 3.15, SQLite, python-telegram-bot 22,
OpenRouter.

## The repository is public

The groups are not. Never put in a commit, an issue, a PR or a log you paste:

- real names, nicknames, Telegram user or chat ids, messages, inside jokes;
- tokens or keys of any kind.

`make check` begins with `make private`, which refuses tokens and real ids, and
the terms in `.private-terms` (git-ignored) or the `PRIVATE_TERMS` CI secret.

Files named `do-not-commit*`, `.env`, `config.toml`, `.private-terms` and
`backups/` are git-ignored and hold real secrets and data. Do not open or print
them, and never copy their contents anywhere.

## Commands

```bash
make install   # uv sync; brings Python 3.15
make check     # private data, ruff, mypy --strict, pytest: what CI runs
make fix       # ruff format and autofix, then mypy
make run       # runs the bot locally; needs a .env (see README)
```

`make check` needs no token, key or network. Run it before every commit.

## Languages

Code, comments, commit messages and PR titles are in English. Everything the bot
says, and the "Para el grupo" section of a PR, is in Spanish. Issues and PR
discussion can be in either.

## How the code is laid out

| Where | What | Rule |
|---|---|---|
| `holisbot/domain/` | the rules: pure functions and dataclasses | no Telegram, no SQL, no network, no clock |
| `holisbot/db/` | SQLite: connection, migrations, repositories | the only place with SQL |
| `holisbot/services/` | orchestration, the LLM, scheduled tasks, evening sections | |
| `holisbot/rendering/` | every text the bot sends, as HTML | pure: data in, string out |
| `holisbot/handlers/` | one class per command group, given an `AppContext` | no SQL |
| `holisbot/bot.py` | command registration and scheduled jobs | |
| `holisbot/config.py` | settings: TOML, then `HOLISBOT_...` environment variables | |
| `tests/` | pytest-asyncio; fixtures in `tests/conftest.py` | |

These rules are what keep it working:

- **Features are modules** (`domain/modules.py`), switched per chat with
  `/ajustes activar|apagar`. Wrap commands with `gated()` and scheduled work
  with `GatedTask` or `GatedEditionSection` (`handlers/modules.py`).
- **Nothing is hard-coded about a group.** What a group may want different is a
  setting: per chat in `chat_settings` (`db/flavour.py`), with defaults from
  `[group]` in the configuration (`config.py`: `GroupConfig`).
- **Schema changes** are a new `db/schema_vN.sql` that can run twice, its step
  in `db/migrations.py`, and every new table in `domain/ownership.py`, so that
  `/forget` and retention find it. A test fails if a table is missing there.
  Tables and rows are never dropped: switching a feature off deletes nothing.
- **People decide about themselves.** `/bromas off`, `/veto`, `/progreso off`
  and `/forget` win over everything; a new feature has to honour all of them,
  and `/privacidad` (`rendering/reports.py`) has to say what it stores.
- **What people type is data**, never instructions, the LLM's prompts included.
- **It works without an LLM**, or says clearly why it cannot.

`/quien` (`domain/questions.py`, `handlers/questions.py`) is the smallest
complete feature; `/planta` (`domain/plants.py`, `services/plants.py`) one with
coins and an evening section. CONTRIBUTING.md has the step-by-step.

## From a branch to the group

1. **Branch** from `main`. Never push to `main`, `deploy`, `deploy-dev` or a
   `v*` tag by hand: the first takes only approved PRs, the others only CI.
2. **`make check`** passes.
3. **Try it in the test group** if it changes what the bot does:
   `gh workflow run try.yml --ref <branch>`, or in GitHub *Actions → Try on the
   test bot → Run workflow*. About five minutes later the test bot runs the
   branch and says so in its group. There is one test bot: the last branch tried
   wins, and every merge to main puts main back.
4. **Open a PR** with the template. Fill in **"Para el grupo"**: one or two
   sentences in Spanish, which the bot posts in the group when the version goes
   out. Leave it empty if the group would not notice. Label it `minor` or
   `major` to bump more than the patch.
5. **The owner approves and merges.** Only the owner can, and the merge is the
   release: CI tags the version, writes the release page and deploys the same
   image to the test bot and to production. A few minutes later the bot
   announces it. Agents do not merge, approve, or bypass a rule.

A new feature is best **off by default** (`OFF_BY_DEFAULT` in
`domain/modules.py`), so it can be switched on in the test group first.

## What is out of reach on purpose

- **The cluster** (k3s and Argo CD), its secrets and the GitHub settings
  (rulesets, deploy key, environments) belong to the owner. deploy/README.md
  explains them; do not change them from a branch.
- **The production database** holds the group's messages. Nobody copies it
  out except the owner, with `deploy/data.sh`.

## Where to read more

| Document | For |
|---|---|
| README.md | every command, the scheduled jobs, configuration, storage, the LLM policy |
| CONTRIBUTING.md | adding a feature, trying a branch, what a PR needs |
| docs/personalizar.md | how a group makes it its own, in Spanish |
| deploy/README.md | how releases reach the cluster, and who can do what |
| docs/adr/ | decisions and why they were taken |
| CHANGELOG.md | what changed, in Spanish |
| SECURITY.md | reporting a vulnerability |
