# Deployment

```
branch -> "Try on the test bot" -> image -> deploy-dev -> holisbot-dev
PR -> checks -> the owner approves -> merge -> image -> deploy-dev -> holisbot-dev
                                                    -> deploy     -> holisbot
                                                    -> tag v0.4.2 and its release page
```

Approving and merging is releasing. CI picks the version from the pull requests
since the last tag (label one `minor` or `major` to bump more than the patch),
puts it and their "Para el grupo" sections into the image, and renders
`deploy/dev` and `deploy/prod` with the image pinned by digest. Argo CD, inside
the cluster, watches two branches: `deploy-dev` for the test bot, `deploy` for
production. GitHub never has access to the cluster.

Any collaborator can put a branch on the test bot (CONTRIBUTING.md); the bot
says so in its group. That code runs with the test bot's token and LLM key: keep
a low spending limit on that key. A database left by a branch with a newer
schema is set aside there (`HOLISBOT_APP__SET_ASIDE_NEWER_DB`, test bot only) so
the next one starts. Production only moves with main.

Argo CD can only touch Deployments, volume claims and network policies in
`holisbot` and `holisbot-dev`. It cannot read their secrets.

## When the cluster is ready

You need `kubectl` pointing at it, a default StorageClass (k3s brings one) and
amd64 or arm64 nodes. The script checks all three, shows which cluster it is
about to change and asks first.

```bash
deploy/bootstrap.sh argocd
deploy/bootstrap.sh dev do-not-commit-dev.env
kubectl -n argocd get applications          # Synced, then Healthy
kubectl -n holisbot-dev logs deploy/holisbot
```

The file has one `HOLISBOT_...=value` per line and **no quotes**. Keep the
`do-not-commit` prefix: git and Docker both ignore it. Run the same command again
after changing it.

| Key | |
|---|---|
| `HOLISBOT_TELEGRAM__BOT_TOKEN` | from @BotFather; a different bot per environment |
| `HOLISBOT_TELEGRAM__ALLOWED_CHAT_IDS` | `[-1001234567890]` |
| `HOLISBOT_TELEGRAM__ADMIN_USER_IDS` | `[123456789]` |
| `HOLISBOT_LLM__API_KEY` | OpenRouter; use one with its own limit for dev |

How every group starts (`HOLISBOT_GROUP__...`) can go in the same file: see
[docs/personalizar.md](../docs/personalizar.md).

### Production

Every merge already renders it; it runs once it has its secret:

```bash
deploy/bootstrap.sh prod do-not-commit-prod.env
```

Use another bot from @BotFather: two copies with the same token steal each
other's messages.

### Upgrading k3s

Try the version first, with the **Deployment test** workflow: *Run workflow* takes
the k3s image. Then `deploy/data.sh save` for each environment before upgrading.

### Who can do what

`deploy-dev` is open to collaborators. The `deploy` branch and `v*` tags only
take pushes from the deploy key, whose
private half is the `DEPLOY_KEY` secret of the `production` environment, which
only `main` can use. A pull request cannot reach it, so it cannot deploy.

Pull requests come only from collaborators, and main takes one only with the
approval of a code owner (`.github/CODEOWNERS`). Admins may merge their own
through a pull request, checks green. `scripts/setup_github.sh` sets all of it
up, as the admin; `--rotate` replaces the deploy key.

## Day to day

- **What is running:** `kubectl -n argocd get applications`
- **Back to an earlier version:** revert the commit in the `deploy` branch. A
  version with an older database schema also needs its database copy restored.
- **The data** is in the `holisbot-data` volume claim. Argo CD never deletes it,
  but the disk belongs to one node, nightly backups included: losing that node
  loses it. Take copies out with `deploy/data.sh save prod`. They hold everybody's
  messages and `/forget` cannot reach them, so keep few and keep them safe.
- **Putting a database in**, from a copy or from statisbot: stop the old bot, then
  `deploy/data.sh load prod path/to/database.db`. What was there stays on the disk
  as `replaced-*.db`, where `/forget` does not look either: delete it once the new
  one works.

## Testing this

`scripts/test_deploy.sh` does all of the above on a k3s in Docker, without
secrets and without touching your kubectl configuration. CI runs it on every pull
request that changes `deploy/`.
