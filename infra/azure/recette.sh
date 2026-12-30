#!/usr/bin/env bash
# Run on a dedicated Ubuntu x86_64 VM. Transfer only the chart and built artifacts.
set -euo pipefail
cd "$(dirname "$0")/../.."
host=${1:?Azure public DNS required}
tag=${2:?release tag required}
[[ $host =~ ^[a-z0-9-]+\.[a-z0-9]+\.cloudapp\.azure\.com$ && $tag =~ ^[0-9a-f]{7,40}$ ]]
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -qy --no-install-recommends ca-certificates curl certbot docker.io ansible-core openssl
systemctl enable --now docker
if [ ! -f "/etc/letsencrypt/live/$host/fullchain.pem" ]; then
  certbot certonly --standalone --non-interactive --agree-tos --register-unsafely-without-email -d "$host"
fi
v=v3.18.6
archive=helm-$v-linux-amd64.tar.gz
curl -fSsL --retry 3 "https://get.helm.sh/$archive" -o "$archive"
curl -fSsL --retry 3 "https://get.helm.sh/$archive.sha256sum" | sha256sum -c -
tar xzf "$archive" linux-amd64/helm
install -m755 linux-amd64/helm /usr/local/bin/helm
ansible-playbook -i localhost, -c local infra/ansible/site.yml
export KUBECONFIG=/etc/rancher/k3s/k3s.yaml
ln -sf /usr/local/bin/k3s /usr/local/bin/kubectl
for pair in api:backend web:frontend; do
  image=smartrecruitia-${pair%:*}:$tag
  docker build -t "$image" "${pair#*:}"
  docker save "$image" | k3s ctr images import -
done
kubectl wait --for=create crd/serverstransports.traefik.io --timeout=240s
python3 devops/bootstrap.py recette
kubectl -n sr-recette create secret tls site-tls --cert="/etc/letsencrypt/live/$host/fullchain.pem" --key="/etc/letsencrypt/live/$host/privkey.pem" --dry-run=client -o yaml | kubectl apply -f -
helm upgrade --install sr devops -n sr-recette --set environment=recette,tls=true,monitoring=false --set-string host="$host",tag="$tag" --atomic --timeout 12m
python3 devops/verify_mtls.py recette
kubectl -n sr-recette get deployments,ingress,pvc
curl -fsS --retry 8 --retry-all-errors --resolve "$host:443:127.0.0.1" "https://$host/api/health"
