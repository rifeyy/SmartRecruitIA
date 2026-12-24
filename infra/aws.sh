#!/usr/bin/env bash
# Explicit opt-in for billable resources. Use only in a dedicated account.
set -euo pipefail
cd "$(dirname "$0")/.."
: "${STATE_BUCKET:?existing private versioned S3 bucket}" "${AWS_REGION:?}" "${TF_VAR_admin_cidr:?}" "${SSH_KEY:?}"
export TF_VAR_region="$AWS_REGION"
TF_VAR_public_key=$(ssh-keygen -y -f "$SSH_KEY")
export TF_VAR_public_key
test -n "$TF_VAR_public_key"
[[ $(aws s3api get-bucket-versioning --bucket "$STATE_BUCKET" --query Status --output text) == Enabled ]]
terraform -chdir=infra init -reconfigure -input=false -backend-config="bucket=$STATE_BUCKET" \
  -backend-config="region=$AWS_REGION" -backend-config=key=smartrecruit/emsi.tfstate
case "${1:-plan}" in
  plan) terraform -chdir=infra plan -input=false; exit ;;
  destroy)
    [[ ${CONFIRM_DESTROY:-} == sr-emsi-delete-data ]] || exit 2
    terraform -chdir=infra destroy -auto-approve -input=false; exit ;;
  up)
    [[ ${CONFIRM_COST:-} == sr-emsi ]] || exit 2 ;;
  *) exit 2 ;;
esac
terraform -chdir=infra apply -input=false -auto-approve
host=$(terraform -chdir=infra output -raw host)
instance=$(terraform -chdir=infra output -raw instance_id)
dir=$(mktemp -d)
trap 'rm -f "$dir/hosts" "$dir/config" "$dir/console"; if [[ -S "$dir/socket" ]]; then ssh -S "$dir/socket" -O exit "ubuntu@$host"; fi; rmdir "$dir"' EXIT
# Trust only a host key also present in the authenticated EC2 console output.
for i in {1..40}; do
  aws ec2 get-console-output --instance-id "$instance" --latest --query Output --output text > "$dir/console"
  if ssh-keyscan -T 4 -t ed25519 "$host" > "$dir/hosts" 2>/dev/null &&
     grep -Fq "$(ssh-keygen -lf "$dir/hosts" | awk '{print $2}')" "$dir/console"; then break; fi
  sleep 5
done
fingerprint=$(ssh-keygen -lf "$dir/hosts" | awk '{print $2}')
test -n "$fingerprint" && grep -Fq "$fingerprint" "$dir/console" || exit 1
export ANSIBLE_SSH_COMMON_ARGS="-o StrictHostKeyChecking=yes -o UserKnownHostsFile=$dir/hosts"
ansible-playbook -i "$host," -u ubuntu --private-key "$SSH_KEY" infra/ansible/site.yml
ssh -o StrictHostKeyChecking=yes -o UserKnownHostsFile="$dir/hosts" -o ExitOnForwardFailure=yes \
  -M -S "$dir/socket" -i "$SSH_KEY" -fN -L 127.0.0.1:16443:127.0.0.1:6443 "ubuntu@$host"
umask 077
ssh -S "$dir/socket" "ubuntu@$host" sudo cat /etc/rancher/k3s/k3s.yaml | sed 's/127.0.0.1:6443/127.0.0.1:16443/' > "$dir/config"
export KUBECONFIG="$dir/config"
bash devops/release.sh "${TARGET:-recette}" "${REVISION:?}"
