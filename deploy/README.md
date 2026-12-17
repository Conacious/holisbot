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

## First time

```bash
kubectl apply -f deploy/argocd/namespaces.yaml
kubectl apply -f deploy/argocd/roles.yaml
kubectl apply --server-side -k deploy/argocd
kubectl wait --for=condition=Established crd/appprojects.argoproj.io crd/applications.argoproj.io
kubectl apply -f deploy/argocd/project.yaml
```

Create one secret per environment from a file kept out of git, one
`HOLISBOT_...=value` per line and **no quotes**, then the application:

```bash
kubectl -n holisbot-dev create secret generic holisbot-config --from-env-file=do-not-commit-dev.env
kubectl apply -f deploy/argocd/app-dev.yaml
```

| Key | |
|---|---|
| `HOLISBOT_TELEGRAM__BOT_TOKEN` | from @BotFather; a different bot per environment |
| `HOLISBOT_TELEGRAM__ALLOWED_CHAT_IDS` | `[-1001234567890]` |
| `HOLISBOT_TELEGRAM__ADMIN_USER_IDS` | `[123456789]` |
| `HOLISBOT_LLM__API_KEY` | OpenRouter; use one with its own limit for dev |

The bot reads the secret when it starts: after changing it,
`kubectl -n holisbot-dev rollout restart deployment holisbot`.

## Day to day

- **What is running:** `kubectl -n argocd get applications`
- **Back to an earlier version:** revert the commit in the `deploy` branch. A
  version with an older database schema also needs its database copy restored.
- **The data** is in the `holisbot-data` volume claim. Argo CD never deletes it,
  but the disk belongs to one node: until there are copies elsewhere, losing that
  node loses it.
