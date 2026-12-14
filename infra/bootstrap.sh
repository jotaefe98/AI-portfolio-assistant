#!/usr/bin/env bash
# One-off: create the bucket that holds Terraform's state. Everything else is Terraform.
#   bash infra/bootstrap.sh <project-id> [region]
set -euo pipefail
project="${1:?usage: bootstrap.sh <project-id> [region]}"
region="${2:-europe-west1}"
bucket="${project}-tfstate"

if gcloud storage buckets describe "gs://${bucket}" --project "$project" >/dev/null 2>&1; then
  echo "State bucket gs://${bucket} already exists."
else
  gcloud storage buckets create "gs://${bucket}" --project "$project" --location "$region" \
    --uniform-bucket-level-access --public-access-prevention
  echo "Created gs://${bucket}."
fi
# Versioning keeps every past state, so a bad apply can be traced and undone.
gcloud storage buckets update "gs://${bucket}" --versioning >/dev/null
echo "Next: cd infra && terraform init -backend-config=\"bucket=${bucket}\""
