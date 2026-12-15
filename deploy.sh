#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")"

project="${GCP_PROJECT:?Please set GCP_PROJECT env}"
region="asia-east1"
repository="emotionsense"
image_name="emotionsense"
tag="$(date +%Y%m%d-%H%M%S)"
cloud_run_service="emotionsense"
min_instances="1"
max_instances="2"
concurrency="16"
timeout="90"

image="${region}-docker.pkg.dev/${project}/${repository}/${image_name}:${tag}"
echo "$image"

echo "Build frontend..."
pnpm --dir web build

echo "Build the docker image..."
docker image build --platform linux/amd64 -t "${image}" .

echo "Upload the image to Artifact Registry..."
docker image push "${image}"

echo "Update Cloud Run..."
gcloud run services update "$cloud_run_service" \
  --project "${project}" \
  --region "${region}" \
  --image "${image}" \
  --min-instances "${min_instances}" \
  --max-instances "${max_instances}" \
  --concurrency "${concurrency}" \
  --timeout "${timeout}"
