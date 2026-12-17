#!/usr/bin/env bash
# Render one environment with its image digest and push it to the `deploy` branch,
# which is what Argo CD watches. Runs in CI: publish_manifests.sh dev|prod sha256:...
set -euo pipefail

environment=$1 digest=$2
[[ $environment =~ ^(dev|prod)$ && $digest =~ ^sha256:[0-9a-f]{64}$ ]] || { echo "bad arguments" >&2; exit 2; }

rendered=$(kubectl kustomize "deploy/$environment" |
  sed "s|ghcr.io/conacious/holisbot:unreleased|ghcr.io/conacious/holisbot@$digest|")
grep -qF "holisbot@$digest" <<<"$rendered" || { echo "image not replaced" >&2; exit 1; }

commit=$(git rev-parse HEAD)
tree=$(mktemp -d)
if git fetch --quiet origin deploy; then
  git worktree add --quiet --detach "$tree" FETCH_HEAD
else
  git worktree add --quiet --detach "$tree"
  git -C "$tree" checkout --quiet --orphan deploy
  git -C "$tree" rm -rfq .
fi
mkdir -p "$tree/$environment"
printf '%s\n' "$rendered" >"$tree/$environment/manifests.yaml"
git -C "$tree" add "$environment"
if git -C "$tree" diff --cached --quiet; then
  echo "$environment already runs $digest"
else
  git -C "$tree" -c user.name='github-actions[bot]' \
    -c user.email='41898282+github-actions[bot]@users.noreply.github.com' \
    commit --quiet -m "$environment: $commit"
  git -C "$tree" push --quiet origin HEAD:refs/heads/deploy
  echo "$environment now runs $digest"
fi
git worktree remove --force "$tree"
