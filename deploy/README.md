# Deployment

```
PR -> checks -> merge -> image -> holisbot-dev      (automatic)
                                       |
                              git tag v1.2.0 -> holisbot   (the same image)
```

CI renders `deploy/dev` or `deploy/prod` with the image pinned by digest and
commits it to the `deploy` branch. Argo CD, inside the cluster, watches that
branch and applies it. GitHub never has access to the cluster.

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

It does not exist until the first tag. Only the repository's admins can create one.

```bash
git tag v1.0.0 origin/main && git push origin v1.0.0      # wait for the Release workflow
deploy/bootstrap.sh prod do-not-commit-prod.env
```

Use another bot from @BotFather: two copies with the same token steal each
other's messages.

### Upgrading k3s

Try the version first, with the **Deployment test** workflow: *Run workflow* takes
the k3s image. Then `deploy/data.sh save` for each environment before upgrading.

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
