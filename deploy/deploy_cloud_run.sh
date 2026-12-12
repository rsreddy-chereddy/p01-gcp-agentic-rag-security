#!/usr/bin/env bash
# Deploy p01 to Cloud Run. Run from the repo root after `gcloud auth login`.
set -euo pipefail
PROJECT_ID=${PROJECT_ID:?set PROJECT_ID}
REGION=${REGION:-us-central1}
REPO=genai-projects
SERVICE=p01-secure-agentic-rag
IMAGE=$REGION-docker.pkg.dev/$PROJECT_ID/$REPO/$SERVICE:$(git rev-parse --short HEAD 2>/dev/null || date +%s)

gcloud config set project "$PROJECT_ID"
gcloud services enable run.googleapis.com artifactregistry.googleapis.com cloudbuild.googleapis.com \
  aiplatform.googleapis.com secretmanager.googleapis.com storage.googleapis.com

# 1. Artifact Registry repo (idempotent)
gcloud artifacts repositories describe $REPO --location "$REGION" >/dev/null 2>&1 || \
  gcloud artifacts repositories create $REPO --repository-format=docker --location "$REGION"

# 2. Service account with least privilege: Vertex AI user + read the ingest bucket + read secrets
SA=$SERVICE-sa@$PROJECT_ID.iam.gserviceaccount.com
gcloud iam service-accounts describe "$SA" >/dev/null 2>&1 || \
  gcloud iam service-accounts create $SERVICE-sa --display-name "$SERVICE runtime"
for role in roles/aiplatform.user roles/secretmanager.secretAccessor roles/storage.objectViewer; do
  gcloud projects add-iam-policy-binding "$PROJECT_ID" --member "serviceAccount:$SA" --role $role --quiet >/dev/null
done

# 3. Qdrant API key in Secret Manager (create once: echo -n KEY | gcloud secrets create qdrant-api-key --data-file=-)
# 4. Build with Cloud Build and push to Artifact Registry
gcloud builds submit . --config=- <<EOF
steps:
- name: gcr.io/cloud-builders/docker
  args: [build, -f, Dockerfile, -t, $IMAGE, .]
images: [$IMAGE]
EOF

# 5. Deploy
gcloud run deploy $SERVICE --image "$IMAGE" --region "$REGION" --service-account "$SA" \
  --no-allow-unauthenticated --memory 2Gi --cpu 1 --max-instances 3 \
  --set-env-vars LLM_PROVIDER=vertex,LLM_MODEL=gemini-2.0-flash,EMBEDDING_MODEL=text-embedding-005,GCP_PROJECT=$PROJECT_ID,GCP_REGION=$REGION,QDRANT_URL=${QDRANT_URL:?set QDRANT_URL},QDRANT_COLLECTION=bank_policies,AUDIT_LOG_PATH=/tmp/audit.log.jsonl \
  --set-secrets QDRANT_API_KEY=qdrant-api-key:latest

URL=$(gcloud run services describe $SERVICE --region "$REGION" --format 'value(status.url)')
echo "Deployed: $URL"
echo "Test: curl -H \"Authorization: Bearer \$(gcloud auth print-identity-token)\" -X POST $URL/ask -H 'Content-Type: application/json' -d '{\"question\":\"How long do I have to raise a card dispute?\"}'"
