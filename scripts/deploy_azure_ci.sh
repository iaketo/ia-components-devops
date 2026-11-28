#!/usr/bin/env bash
# Executed by the GitHub-hosted runner after Release.
set -euo pipefail
: "${APP_IMAGE:?}" "${GITHUB_SHA:?}" "${AZURE_VM_ID:?}" "${DEMO_URL:?}" "${RUNNER_TEMP:?}"
[[ "$APP_IMAGE" =~ ^ghcr\.io/iaketo/ia-components-devops@sha256:[a-f0-9]{64}$ ]]
[[ "$GITHUB_SHA" =~ ^[a-f0-9]{40}$ ]]
[[ "$DEMO_URL" == 'https://gmcomponents-1cca08c0d2.westus2.cloudapp.azure.com' ]]
[[ "$AZURE_VM_ID" =~ ^/subscriptions/[a-fA-F0-9-]+/resourceGroups/rg-gmcomponents-ev3/providers/Microsoft.Compute/virtualMachines/gmcomponents-ev3$ ]]
[[ "$(git rev-parse HEAD)" == "$GITHUB_SHA" ]]
[[ "$(git ls-remote origin refs/heads/main | cut -f1)" == "$GITHUB_SHA" ]]
jq -e --arg sha "$GITHUB_SHA" '.commit == $sha' quality-evidence/REVISION.json >/dev/null
work=$(mktemp -d "$RUNNER_TEMP/azure-ci.XXXXXXXX")
trap 'rm -rf -- "$work"' EXIT
mkdir -p "$work/source" reports/azure
# Archive only the tracked deployment files from this exact revision.
git archive "$GITHUB_SHA" deploy/kubernetes monitoring scripts/deploy_azure.sh scripts/ci_metrics.py scripts/check_monitoring.py | tar -xf - -C "$work/source"
cp quality-evidence/coverage.xml "$work/source/coverage.xml"
# Normalize CRLF defensively for older tracked shell files.
sed -i 's/\r$//' "$work/source/scripts/deploy_azure.sh"
tar -czf "$work/bundle.tar.gz" -C "$work/source" .
base64 -w 76 "$work/bundle.tar.gz" > "$work/bundle.b64"
# The VM agent executes this short-lived script as root. No SSH key or PAT is sent.
{
  printf '%s\n' '#!/bin/sh' 'set -eu' 'umask 077' 'work=$(mktemp -d /tmp/gmcomponents-ci.XXXXXXXX)' 'trap '\''rm -rf -- "$work"'\'' EXIT' 'cd "$work"' "base64 -d > bundle.tar.gz <<'GM_BUNDLE_END'"
  cat "$work/bundle.b64"
  printf '%s\n' 'GM_BUNDLE_END' 'tar -xzf bundle.tar.gz'
  printf 'export APP_IMAGE=%s VCS_REF=%s\n' "$APP_IMAGE" "$GITHUB_SHA"
  cat <<'REMOTE'
bash scripts/deploy_azure.sh
# Read the actual Deployment, not only the script's printed revision.
k3s kubectl -n gmcomponents get deployment gmcomponents -o json | python3 -c 'import os,json,sys; d=json.load(sys.stdin); t=d["spec"]["template"]; assert t["metadata"]["annotations"]["org.opencontainers.image.revision"]==os.environ["VCS_REF"]; assert next(c["image"] for c in t["spec"]["containers"] if c["name"]=="app")==os.environ["APP_IMAGE"]; assert d["status"]["readyReplicas"]==2'
printf '\nMonitoring evidence: '
cat reports/azure/monitoring.json
printf '\n'
REMOTE
  printf 'printf "%%s\\n" "AZURE_DEPLOY_VERIFIED:%s:%s:%s"\n' "$GITHUB_RUN_ID" "$GITHUB_RUN_ATTEMPT" "$GITHUB_SHA"
} > "$work/remote.sh"
# Bound inline payload size; fail instead of silently truncating the archive.
test "$(wc -c < "$work/remote.sh")" -lt 100000
bash -n "$work/remote.sh"
printf 'Run: %s\nCommit: %s\nImage: %s\nURL: %s\n' "$GITHUB_RUN_ID" "$GITHUB_SHA" "$APP_IMAGE" "$DEMO_URL" > reports/azure/release.txt
az vm run-command invoke --ids "$AZURE_VM_ID" --command-id RunShellScript --scripts "@$work/remote.sh" --only-show-errors --output json > reports/azure/run-command.json
# Azure can report a successful API call even when the guest script failed.
# Require both actual revision/digest verification and a run-specific final marker.
jq -er '[.value[] | select(.code | startswith("ComponentStatus/StdOut")) | .message] | join("\n") | select(length > 0)' reports/azure/run-command.json | tee reports/azure/deployment.log
grep -Fx "Verified revision: $GITHUB_SHA" reports/azure/deployment.log
grep -Fx "Verified image: $APP_IMAGE" reports/azure/deployment.log
grep -Fx "AZURE_DEPLOY_VERIFIED:$GITHUB_RUN_ID:$GITHUB_RUN_ATTEMPT:$GITHUB_SHA" reports/azure/deployment.log
curl -fsS --max-time 15 --retry 12 --retry-delay 5 --retry-all-errors "$DEMO_URL/_stcore/health" | tee reports/azure/public-health.txt
test "$(cat reports/azure/public-health.txt)" = ok
status=$(curl --max-time 15 -sS -o /dev/null -w '%{http_code}' "$DEMO_URL/")
test "$status" = 401
printf 'HTTP root: %s\nHTTPS health: ok\nDeployment: GitHub Actions via OIDC and Azure Run Command\n' "$status" >> reports/azure/release.txt
printf '\n### Azure deployment verified\n- URL: %s\n- Commit: `%s`\n- Image: `%s`\n- HTTPS health: OK\n' "$DEMO_URL" "$GITHUB_SHA" "$APP_IMAGE" >> "$GITHUB_STEP_SUMMARY"
