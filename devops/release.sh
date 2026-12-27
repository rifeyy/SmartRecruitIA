#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
: "${KUBECONFIG:?use a dedicated cluster config}" "${SITE_HOST:?}" "${TLS_CERT:?}" "${TLS_KEY:?}"
envname=${1:?dev, recette or prod}
revision=${2:?full commit SHA}
[[ $envname =~ ^(dev|recette|prod)$ && $revision =~ ^[a-f0-9]{40}$ && $SITE_HOST =~ ^[a-z0-9.-]+$ ]] || exit 2
ns=sr-$envname
tag=sha-$revision
case "${IMAGE_ARCH:-amd64}" in
  amd64) ;;
  arm64) tag=$tag-arm64 ;;
  *) exit 2 ;;
esac
args=()
if [[ -n ${VERCEL_ORIGIN:-} ]]; then
  [[ $VERCEL_ORIGIN == https://smart-recruit-ia.vercel.app ]] || exit 2
  args+=(--set-string "vercelOrigin=$VERCEL_ORIGIN")
fi
if [[ $envname == prod ]]; then
  [[ ${APPROVE_SHA:-} == "$revision" ]] || { echo "Approve the exact tested SHA"; exit 2; }
  args+=(--set-string "smtpServer=$SMTP_HOST:$SMTP_PORT" --set-string "smtpFrom=$SMTP_FROM"
    --set-string "smtpUser=$SMTP_USER" --set-string "alertEmail=$ALERT_EMAIL" --set replicas=2)
fi
python3 devops/bootstrap.py "$envname"
kubectl -n "$ns" create secret tls site-tls --cert="$TLS_CERT" --key="$TLS_KEY" --dry-run=client -o yaml | kubectl apply --server-side -f -
kubectl -n "$ns" create secret generic ghcr --type=kubernetes.io/dockerconfigjson \
  --from-file=.dockerconfigjson="${REGISTRY_CONFIG:?read-only GHCR config}" --dry-run=client -o yaml | kubectl apply --server-side -f -
helm upgrade --install sr devops -n "$ns" --wait --atomic --timeout 8m --history-max 6 \
  --set "environment=$envname,tls=true,monitoring=true,host=$SITE_HOST,pullSecret=ghcr" \
  --set-string prefix=ghcr.io/rifeyy/smartrecruitia --set-string "tag=$tag" "${args[@]}"
python3 devops/verify_mtls.py "$envname"
