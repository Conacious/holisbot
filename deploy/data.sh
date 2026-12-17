#!/usr/bin/env bash
# The database is the only thing that cannot be rebuilt. Copy it out, or put one in.
#
#   deploy/data.sh save dev|prod                  to backups/, which git ignores
#   deploy/data.sh load dev|prod <database.db>    replaces what is there
#
# `load` stops the bot, keeps the old database beside the new one and starts the
# bot again. It also takes a statisbot database, with its -wal if it has one.
# The copies have everybody's messages, and /forget cannot reach them: delete
# them when they are no longer needed.
set -euo pipefail
cd "$(dirname "$0")/.."

die() { echo "error: $*" >&2; exit 1; }
usage() { sed -n '2,10s/^# \{0,1\}//p' "$0" >&2; exit 2; }

[[ $# -ge 2 && $2 =~ ^(dev|prod)$ ]] || usage
action=$1 environment=$2 source=${3:-}
namespace=holisbot app=holisbot
if [[ $environment == dev ]]; then namespace=holisbot-dev app=holisbot-dev; fi
pod=holisbot-data
umask 077
tmp=$(mktemp -d)

# Whole and readable, or not a copy at all. It also folds a -wal into one file.
copy_db() {
  python3 - "$1" "$2" <<'PY'
import sqlite3, sys
source, target = (sqlite3.connect(path) for path in sys.argv[1:])
source.backup(target)
assert target.execute("PRAGMA integrity_check").fetchone()[0] == "ok", "damaged database"
assert target.execute("SELECT 1 FROM sqlite_master WHERE name = 'messages'").fetchone(), "not the bot's"
target.execute("PRAGMA journal_mode = DELETE")
target.close()
PY
}

# A pod that does nothing, with the bot's own image, user and disk.
start_pod() {
  local image
  image=$(kubectl -n "$namespace" get deployment holisbot \
    -o jsonpath='{.spec.template.spec.containers[0].image}') || die "$environment is not deployed yet"
  kubectl -n "$namespace" delete pod "$pod" --ignore-not-found >/dev/null
  kubectl -n "$namespace" apply -f - >/dev/null <<YAML
apiVersion: v1
kind: Pod
metadata: { name: $pod }
spec:
  restartPolicy: Never
  automountServiceAccountToken: false
  terminationGracePeriodSeconds: 1
  activeDeadlineSeconds: 3600
  securityContext:
    { runAsNonRoot: true, runAsUser: 10001, runAsGroup: 10001, fsGroup: 10001, seccompProfile: { type: RuntimeDefault } }
  containers:
    - name: data
      image: $image
      command: [sleep, "3600"]
      securityContext: { allowPrivilegeEscalation: false, capabilities: { drop: [ALL] } }
      volumeMounts: [{ name: data, mountPath: /data }]
  volumes: [{ name: data, persistentVolumeClaim: { claimName: holisbot-data } }]
YAML
  kubectl -n "$namespace" wait --for=condition=Ready "pod/$pod" --timeout=5m >/dev/null
}

in_pod() { kubectl -n "$namespace" exec -i "$pod" -- "$@"; }

paused=false
clean_up() {
  kubectl -n "$namespace" delete pod "$pod" --ignore-not-found --wait=false >/dev/null 2>&1 || true
  # Whatever happened, the bot comes back: with the new database or the old one.
  if $paused; then
    kubectl -n "$namespace" scale deployment/holisbot --replicas=1 >/dev/null || true
    kubectl apply -f "deploy/argocd/app-$environment.yaml" >/dev/null || true
  fi
  rm -rf "$tmp"
}
trap clean_up EXIT

save() {
  local target
  target="backups/$app-$(date +%Y%m%d-%H%M%S).db"
  mkdir -p backups
  start_pod
  # sqlite3's own backup, so it is whole even with the bot writing.
  in_pod python -c '
import os, sqlite3
os.umask(0o077)
source = sqlite3.connect("file:/data/holisbot/holisbot.db?mode=rw", uri=True)
target = sqlite3.connect("/data/holisbot/copy.tmp")
source.backup(target); target.close()'
  in_pod cat /data/holisbot/copy.tmp >"$tmp/copy.db"
  in_pod rm -f /data/holisbot/copy.tmp
  copy_db "$tmp/copy.db" "$target"
  echo "Saved $target"
}

load() {
  [[ -f $source ]] || die "no such file: $source"
  copy_db "$source" "$tmp/new.db"
  # Otherwise Argo CD would start the bot again halfway.
  kubectl -n argocd patch application "$app" --type merge \
    -p '{"spec":{"syncPolicy":{"automated":null}}}' >/dev/null
  paused=true
  kubectl -n "$namespace" scale deployment/holisbot --replicas=0 >/dev/null
  kubectl -n "$namespace" wait --for=delete pod -l app.kubernetes.io/name=holisbot --timeout=3m >/dev/null
  start_pod
  in_pod sh -c 'umask 077; mkdir -p /data/holisbot; cat >/data/holisbot/new.tmp' <"$tmp/new.db"
  local sent received
  sent=$(wc -c <"$tmp/new.db" | tr -d ' ')
  received=$(in_pod sh -c 'wc -c </data/holisbot/new.tmp' | tr -d ' ')
  [[ $sent == "$received" ]] || die "the copy arrived incomplete; nothing has changed"
  # The old one keeps its -wal: without it, it would miss the last messages.
  # shellcheck disable=SC2016  # it expands in the pod
  in_pod sh -c '
    set -e; cd /data/holisbot; old=replaced-$(date +%Y%m%d-%H%M%S).db
    for end in "" -wal -shm; do [ ! -e "holisbot.db$end" ] || mv "holisbot.db$end" "$old$end"; done
    mv new.tmp holisbot.db'
  echo "Loaded. The bot is starting; the old database is still on its disk as replaced-*.db"
}

case $action in
  save) save ;;
  load) [[ -n $source ]] || usage; load ;;
  *) usage ;;
esac
