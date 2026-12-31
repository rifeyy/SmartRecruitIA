#!/usr/bin/env bash
set -euo pipefail
terraform -chdir=infra fmt -recursive -check
terraform -chdir=infra init -backend=false -input=false
terraform -chdir=infra validate
terraform -chdir=infra test
terraform -chdir=infra/oci init -backend=false -input=false
terraform -chdir=infra/oci validate
terraform -chdir=infra/oci test
terraform -chdir=infra/azure init -backend=false -input=false
terraform -chdir=infra/azure validate
terraform -chdir=infra/azure test
python3 -m py_compile infra/azure/deploy.py
for script in devops/*.sh infra/*.sh infra/azure/*.sh; do bash -n "$script"; done
ansible-playbook --syntax-check -i localhost, infra/ansible/site.yml
helm lint devops -n sr-dev --set monitoring=true
helm template sr devops -n sr-dev --set tls=true --set-string vercelOrigin=https://smart-recruit-ia.vercel.app | grep 'APP_CORS_ALLOWED_ORIGINS: "https://dev.smartrecruit.test,https://smart-recruit-ia.vercel.app"' >/dev/null
for invalid in 'tls=false,vercelOrigin=https://smart-recruit-ia.vercel.app' 'tls=true,vercelOrigin=https://untrusted.vercel.app'; do
  if helm template sr devops -n sr-dev --set "$invalid" >/dev/null 2>&1; then
    echo "Unexpected origin accepted"; exit 1
  fi
done
helm template sr devops -n sr-recette --set environment=recette,monitoring=true > /dev/null
helm template sr devops -n sr-prod --set environment=prod,tls=true,monitoring=true \
  --set host=prod.example.test,tag=sha-0000000000000000000000000000000000000000 \
  --set smtpServer=smtp.example.test:587,smtpUser=ops,smtpFrom=ops@example.test,alertEmail=ops@example.test > /dev/null
if helm template sr devops -n sr-prod --set environment=prod >/dev/null 2>&1; then
  echo "Production without TLS was accepted"; exit 1
fi
docker run --rm --entrypoint promtool -v "$PWD/devops/monitoring:/rules:ro" -w /rules \
  prom/prometheus@sha256:a6f2ddb4d32d78318cb4b13444db5bc15121785be19b74599ae1067a9a20761c test rules tests.yml
