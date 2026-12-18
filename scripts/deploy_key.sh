#!/usr/bin/env bash
# Let git in CI push over SSH with the deploy key, the only key the rulesets let
# write the deploy branch and v* tags. It lives in the "production" environment,
# which only main can use. Reads DEPLOY_KEY; GitHub's host keys come from its API.
set -euo pipefail
[[ -n ${DEPLOY_KEY:-} ]] || { echo "no DEPLOY_KEY: is the job in the production environment?" >&2; exit 1; }
dir=$(mktemp -d)
printf '%s\n' "$DEPLOY_KEY" >"$dir/key"
chmod 600 "$dir/key"
curl -fsS https://api.github.com/meta |
  python3 -c 'import json,sys; [print("github.com", k) for k in json.load(sys.stdin)["ssh_keys"]]' >"$dir/known_hosts"
git config --global core.sshCommand "ssh -i $dir/key -o IdentitiesOnly=yes -o UserKnownHostsFile=$dir/known_hosts"
git remote set-url --push origin "git@github.com:${GITHUB_REPOSITORY}.git"
