#!/usr/bin/env bash
# Everything the cluster needs, once. Safe to run again.
#
#   deploy/bootstrap.sh argocd            install Argo CD and its permissions
#   deploy/bootstrap.sh dev  <file.env>   the secret and the application of one
#   deploy/bootstrap.sh prod <file.env>   environment, from a file git ignores
#
# It uses your current kubectl context, shows it and asks first. --yes skips that.
set -euo pipefail
cd "$(dirname "$0")/.."

die() { echo "error: $*" >&2; exit 1; }
usage() { sed -n '2,9s/^# \{0,1\}//p' "$0" >&2; exit 2; }

yes=false args=()
for arg in "$@"; do
  if [[ $arg == --yes ]]; then yes=true; else args+=("$arg"); fi
done
[[ ${#args[@]} -ge 1 ]] || usage
target=${args[0]} env_file=${args[1]:-}

# Before touching anything: is this the right cluster, and can it run the bot?
check_cluster() {
  kubectl version >/dev/null 2>&1 || die "kubectl cannot reach a cluster"
  echo "Context: $(kubectl config current-context)"
  kubectl get nodes -o wide
  kubectl wait --for=condition=Ready nodes --all --timeout=60s >/dev/null || die "a node is not ready"
  local arch
  for arch in $(kubectl get nodes -o jsonpath='{.items[*].status.nodeInfo.architecture}'); do
    [[ $arch == amd64 || $arch == arm64 ]] || die "there is no image for $arch"
  done
  grep -q 'is-default-class: "true"' <<<"$(kubectl get storageclass -o yaml)" ||
    die "no default StorageClass: the bot's disk would never be created"
  if ! $yes; then
    read -r -p "Continue on this cluster? [y/N] " answer
    [[ $answer == [yY] ]] || die "nothing changed"
  fi
}

# A ClusterRoleBinding left by an older Argo CD would hand these service
# accounts the whole cluster, whatever roles.yaml says.
check_no_cluster_rights() {
  local found
  found=$(kubectl get clusterrolebindings -o jsonpath='{range .items[*]}{.metadata.name}{" "}{range .subjects[*]}{.namespace}{" "}{end}{"\n"}{end}' |
    awk '{ for (i = 2; i <= NF; i++) if ($i == "argocd") { print $1; break } }' | tr '\n' ' ')
  [[ -z $found ]] || die "these give Argo CD the whole cluster; delete them first: $found"
}

install_argocd() {
  check_no_cluster_rights
  kubectl apply -f deploy/argocd/namespaces.yaml
  kubectl apply -f deploy/argocd/roles.yaml
  kubectl apply --server-side -k deploy/argocd
  # Not `kubectl wait`: it fails on a definition too new to have a status.
  local tries=0
  until kubectl apply -f deploy/argocd/project.yaml 2>/dev/null; do
    ((tries += 1))
    [[ $tries -lt 30 ]] || die "the cluster does not accept Argo CD's definitions"
    sleep 2
  done
  kubectl -n argocd rollout status --timeout=5m deployment/argocd-repo-server
  kubectl -n argocd rollout status --timeout=5m statefulset/argocd-application-controller
  echo "Argo CD is running. Next: deploy/bootstrap.sh dev <file.env>"
}

# Says which key is wrong and never prints a value.
check_env_file() {
  [[ -f $env_file ]] || die "no such file: $env_file"
  if git ls-files --error-unmatch "$env_file" >/dev/null 2>&1; then
    die "git tracks $env_file: take it out and change what is in it"
  fi
  local key quoted
  for key in TELEGRAM__BOT_TOKEN TELEGRAM__ALLOWED_CHAT_IDS TELEGRAM__ADMIN_USER_IDS; do
    grep -qE "^HOLISBOT_$key=.+" "$env_file" || die "HOLISBOT_$key is missing or empty"
  done
  grep -qE '^HOLISBOT_LLM__API_KEY=.+' "$env_file" ||
    echo "warning: no HOLISBOT_LLM__API_KEY, so no trials and no summaries"
  # kubectl keeps quotes as part of the value, unlike docker compose.
  quoted=$(grep -E "^[A-Za-z_0-9]+=['\"]" "$env_file" | cut -d= -f1 | tr '\n' ' ' || true)
  [[ -z $quoted ]] || die "remove the quotes around: $quoted"
}

deploy_environment() {
  local namespace=holisbot app=holisbot
  if [[ $target == dev ]]; then namespace=holisbot-dev app=holisbot-dev; fi
  kubectl get namespace "$namespace" >/dev/null 2>&1 || die "run deploy/bootstrap.sh argocd first"
  # Server-side: the client-side kind keeps a second copy of the secret in an annotation.
  kubectl -n "$namespace" create secret generic holisbot-config \
    --from-env-file="$env_file" --dry-run=client -o yaml |
    kubectl apply --server-side --force-conflicts -f -
  kubectl apply -f "deploy/argocd/app-$target.yaml"
  # A running bot only reads the secret when it starts.
  if kubectl -n "$namespace" get deployment holisbot >/dev/null 2>&1; then
    kubectl -n "$namespace" rollout restart deployment/holisbot
  fi
  echo "Done. Argo CD syncs in a minute or so: kubectl -n argocd get application $app"
}

case $target in
  argocd) check_cluster; install_argocd ;;
  dev | prod) [[ -n $env_file ]] || usage; check_env_file; check_cluster; deploy_environment ;;
  *) usage ;;
esac
