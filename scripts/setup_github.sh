#!/usr/bin/env bash
# Lock a fork of this repository down the way deploy/README.md describes. Run it
# once, as the repository's admin, with `gh` logged in as that admin:
#
#   scripts/setup_github.sh            # set up, keeping a deploy key that is there
#   scripts/setup_github.sh --rotate   # and replace the deploy key
#
# - Only collaborators open pull requests.
# - Every change to main needs an approval from a code owner (.github/CODEOWNERS);
#   admins may merge their own, through a pull request and with the checks green.
# - Only the deploy key writes the deploy branch and v* tags. Its private half is
#   the DEPLOY_KEY secret of the production environment, which only main can use.
#
# Safe to repeat. Prints no secret: the key goes from a private temp directory
# straight into the secret, and the directory is deleted.
set -euo pipefail

rotate=false
[[ ${1:-} == --rotate ]] && rotate=true
repo=$(gh repo view --json nameWithOwner --jq .nameWithOwner)
say() { printf '\n== %s\n' "$*"; }

say "Who may open pull requests: collaborators"
if ! gh api -X PATCH "repos/$repo" -f pull_request_creation_policy=collaborators_only \
  --jq '"now: " + .pull_request_creation_policy'; then
  echo "Not through the API here: Settings > General > Pull requests > Collaborators only."
fi

say "Environment production, for main only"
gh api -X PUT "repos/$repo/environments/production" \
  -F 'deployment_branch_policy[protected_branches]=false' \
  -F 'deployment_branch_policy[custom_branch_policies]=true' >/dev/null
if ! grep -qx main <<<"$(gh api "repos/$repo/environments/production/deployment-branch-policies" \
  --jq '.branch_policies[].name')"; then
  gh api -X POST "repos/$repo/environments/production/deployment-branch-policies" \
    -f name=main -f type=branch >/dev/null
fi
echo "deploys from: $(gh api "repos/$repo/environments/production/deployment-branch-policies" --jq '[.branch_policies[].name] | join(", ")')"

say "Deploy key"
# Rulesets let every key with write access through, so there must be one only.
# Plain words, not an array: macOS still ships bash 3.2.
writers=$(gh api "repos/$repo/keys" --jq '.[] | select(.read_only | not) | .id')
count=$(wc -w <<<"$writers" | tr -d ' ')
if $rotate || [[ $count != 1 ]] ||
  ! grep -qx DEPLOY_KEY <<<"$(gh api "repos/$repo/environments/production/secrets" --jq '.secrets[].name')"; then
  dir=$(mktemp -d)
  trap 'rm -rf "$dir"' EXIT
  ssh-keygen -q -t ed25519 -N '' -C "$repo deploy" -f "$dir/key"
  gh api "repos/$repo/keys" -f title=deploy -f key="$(cat "$dir/key.pub")" -F read_only=false >/dev/null
  gh secret set DEPLOY_KEY --env production --repo "$repo" <"$dir/key"
  rm -rf "$dir"
  for id in $writers; do gh api -X DELETE "repos/$repo/keys/$id"; done
  echo "new key in place; $count old removed"
else
  echo "kept the one there is (--rotate replaces it)"
fi

# Create the ruleset called $1, or replace the one by that name.
ruleset() {
  local name=$1 body=$2 id
  id=$(gh api "repos/$repo/rulesets" --jq ".[] | select(.name == \"$name\") | .id")
  if [[ -n $id ]]; then
    gh api -X PUT "repos/$repo/rulesets/$id" --input - <<<"$body" >/dev/null
  else
    gh api -X POST "repos/$repo/rulesets" --input - <<<"$body" >/dev/null
  fi
  echo "ruleset: $name"
}

say "Rulesets"
admin='{"actor_id": 5, "actor_type": "RepositoryRole", "bypass_mode": "pull_request"}'
key='{"actor_id": null, "actor_type": "DeployKey", "bypass_mode": "always"}'
ruleset "Owner approves" "$(
  cat <<EOF
{"name": "Owner approves", "target": "branch", "enforcement": "active",
 "conditions": {"ref_name": {"include": ["~DEFAULT_BRANCH"], "exclude": []}},
 "bypass_actors": [$admin],
 "rules": [{"type": "pull_request", "parameters": {
   "required_approving_review_count": 1, "require_code_owner_review": true,
   "dismiss_stale_reviews_on_push": true, "require_last_push_approval": true,
   "required_review_thread_resolution": false, "allowed_merge_methods": ["squash"]}}]}
EOF
)"
ruleset "Deploy branch" "$(
  cat <<EOF
{"name": "Deploy branch", "target": "branch", "enforcement": "active",
 "conditions": {"ref_name": {"include": ["refs/heads/deploy"], "exclude": []}},
 "bypass_actors": [$key],
 "rules": [{"type": "creation"}, {"type": "update"}, {"type": "deletion"},
           {"type": "non_fast_forward"}]}
EOF
)"
ruleset "Release tags" "$(
  cat <<EOF
{"name": "Release tags", "target": "tag", "enforcement": "active",
 "conditions": {"ref_name": {"include": ["refs/tags/v*"], "exclude": []}},
 "bypass_actors": [$key],
 "rules": [{"type": "creation"}, {"type": "update"}, {"type": "deletion"}]}
EOF
)"

say "Done"
echo "Checks stay in the branch protection of main; the approval is the ruleset's."
echo "Give your friends the Write role: Settings > Collaborators."
