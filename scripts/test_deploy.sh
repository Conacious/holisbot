#!/usr/bin/env bash
# The whole deployment on a throwaway k3s in Docker, with no secrets: Argo CD,
# its permissions, both environments and the database scripts.
# It never uses your own kubectl configuration.
set -euo pipefail
cd "$(dirname "$0")/.."

K3S=${K3S_IMAGE:-rancher/k3s:v1.36.8-k3s1}
name=holisbot-test-$$ tmp=$(mktemp -d)
export KUBECONFIG=$tmp/kubeconfig

finish() {
  status=$?
  if [[ $status -ne 0 ]]; then
    kubectl get pods -A || true
    kubectl -n argocd get applications -o yaml | grep -A8 'conditions:\|operationState:' || true
    kubectl get events -A --sort-by=.lastTimestamp | tail -30 || true
  fi
  docker rm -f "$name" >/dev/null 2>&1 || true
  rm -rf "$tmp"
  exit $status
}
trap finish EXIT

step() { echo; echo "== $*"; }
retry() { for _ in $(seq 60); do "$@" >/dev/null 2>&1 && return; sleep 5; done; echo "gave up: $*" >&2; return 1; }

step "k3s: $K3S"
docker run -d --name "$name" --privileged --tmpfs /run --tmpfs /var/run -p 127.0.0.1::6443 "$K3S" \
  server --disable=traefik,servicelb,metrics-server >/dev/null
retry docker exec "$name" test -s /etc/rancher/k3s/k3s.yaml
port=$(docker port "$name" 6443/tcp | head -1 | cut -d: -f2)
docker exec "$name" cat /etc/rancher/k3s/k3s.yaml | sed "s/:6443/:$port/" >"$KUBECONFIG"
retry kubectl get storageclass local-path
retry kubectl wait --for=condition=Ready nodes --all --timeout=5s

step "Leftovers of a cluster-wide Argo CD stop the install"
kubectl create clusterrolebinding argocd-old --clusterrole=cluster-admin \
  --serviceaccount=argocd:argocd-application-controller >/dev/null
if deploy/bootstrap.sh argocd --yes >"$tmp/out" 2>&1; then exit 1; fi
grep -q "delete them first: argocd-old" "$tmp/out"
kubectl delete clusterrolebinding argocd-old >/dev/null

step "Argo CD, twice: it must be safe to repeat"
deploy/bootstrap.sh argocd --yes
deploy/bootstrap.sh argocd --yes >/dev/null

step "Argo CD cannot read secrets or leave its namespaces"
argocd=system:serviceaccount:argocd:argocd-application-controller
for denied in "get secrets -n holisbot" "get secrets -n holisbot-dev" "create pods -n holisbot" \
  "create deployments.apps -n default" "create clusterroles"; do
  # shellcheck disable=SC2086
  if kubectl auth can-i $denied --as="$argocd" >/dev/null 2>&1; then
    echo "it can $denied" >&2
    exit 1
  fi
done
kubectl auth can-i create deployments.apps -n holisbot --as="$argocd"

step "The API server accepts this checkout's manifests"
for environment in dev prod; do
  kubectl kustomize "deploy/$environment" | kubectl apply --dry-run=server -f -
done

step "A bad secrets file is refused without showing it"
printf "HOLISBOT_TELEGRAM__BOT_TOKEN='quoted-value'\nHOLISBOT_TELEGRAM__ALLOWED_CHAT_IDS=[]\nHOLISBOT_TELEGRAM__ADMIN_USER_IDS=[]\n" >"$tmp/bad.env"
if deploy/bootstrap.sh dev "$tmp/bad.env" --yes >"$tmp/out" 2>&1; then exit 1; fi
grep -q "remove the quotes around: HOLISBOT_TELEGRAM__BOT_TOKEN" "$tmp/out"
if grep -q quoted-value "$tmp/out"; then exit 1; fi

step "dev syncs from the deploy branch"
# No such bot: it will not start, and nothing here needs it to.
printf 'HOLISBOT_TELEGRAM__BOT_TOKEN=1:none\nHOLISBOT_TELEGRAM__ALLOWED_CHAT_IDS=[]\nHOLISBOT_TELEGRAM__ADMIN_USER_IDS=[]\n' >"$tmp/dev.env"
deploy/bootstrap.sh dev "$tmp/dev.env" --yes
retry kubectl -n argocd wait --for=jsonpath='{.status.sync.status}'=Synced application/holisbot-dev --timeout=5s
kubectl -n holisbot-dev get deployment,pvc,networkpolicy

step "A database goes in, comes out the same, and the bot is back"
python3 - "$tmp/in.db" <<'PY'
import sqlite3, sys
db = sqlite3.connect(sys.argv[1])
db.execute("CREATE TABLE messages (text TEXT)")
db.executemany("INSERT INTO messages VALUES (?)", [(f"hola {n}",) for n in range(5000)])
db.commit()
PY
deploy/data.sh load dev "$tmp/in.db"
test "$(kubectl -n holisbot-dev get deployment holisbot -o jsonpath='{.spec.replicas}')" = 1
grep -q selfHeal <<<"$(kubectl -n argocd get application holisbot-dev -o jsonpath='{.spec.syncPolicy.automated}')"
# The bot may be migrating it as it starts, so compare what must not change.
saved=$(deploy/data.sh save dev | sed -n 's/^Saved //p')
python3 - "$saved" <<'PY'
import sqlite3, sys
count = sqlite3.connect(sys.argv[1]).execute("SELECT COUNT(*) FROM messages").fetchone()[0]
assert count == 5000, count
PY
rm -f "$saved"

echo; echo "The deployment works."
