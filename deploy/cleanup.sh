#!/usr/bin/env bash
# Remove everything deploy_cloud_run.sh created, to stop billing.
set -euo pipefail
PROJECT_ID=${PROJECT_ID:?set PROJECT_ID}; REGION=${REGION:-us-central1}; SERVICE=p01-secure-agentic-rag
gcloud run services delete $SERVICE --region "$REGION" --quiet || true
gcloud artifacts docker images delete "$REGION-docker.pkg.dev/$PROJECT_ID/genai-projects/$SERVICE" --delete-tags --quiet || true
gcloud iam service-accounts delete "$SERVICE-sa@$PROJECT_ID.iam.gserviceaccount.com" --quiet || true
echo "Cleaned up. Delete the Qdrant Cloud cluster from its console if you no longer need it."
