#!/usr/bin/env bash

# Exit immediately if a command exits with a non-zero status
set -e

echo "=== Deploying Serverless Event-Driven Document Processing Pipeline ==="

# 1. Configuration and Defaults
# Retrieve Project ID from active gcloud config if not set
if [ -z "$PROJECT_ID" ]; then
  PROJECT_ID=$(gcloud config get-value project)
  if [ -z "$PROJECT_ID" ]; then
    echo "Error: PROJECT_ID environment variable is not set and could not be read from gcloud config."
    echo "Please set it using: export PROJECT_ID=your-project-id"
    exit 1
  fi
fi

# Retrieve Region from active gcloud config, default to us-central1 if not set
if [ -z "$REGION" ]; then
  REGION=$(gcloud config get-value compute/region)
  if [ -z "$REGION" ]; then
    REGION="us-central1"
  fi
fi

# Set names for resources
BUCKET_NAME="${BUCKET_NAME:-${PROJECT_ID}-document-ingest}"
BQ_DATASET="${BQ_DATASET:-document_pipeline}"
BQ_TABLE="${BQ_TABLE:-metadata}"
TOPIC_NAME="gcs-file-uploads"
SUB_NAME="gcs-file-uploads-sub"
PROCESSOR_SA="doc-processor-sa"
PROCESSOR_SA_EMAIL="${PROCESSOR_SA}@${PROJECT_ID}.iam.gserviceaccount.com"
INVOKER_SA="run-invoker-sa"
INVOKER_SA_EMAIL="${INVOKER_SA}@${PROJECT_ID}.iam.gserviceaccount.com"

echo "Using Configuration:"
echo "  - Project ID:     $PROJECT_ID"
echo "  - Region:         $REGION"
echo "  - GCS Bucket:     gs://$BUCKET_NAME"
echo "  - Pub/Sub Topic:  $TOPIC_NAME"
echo "  - Subscription:   $SUB_NAME"
echo "  - BQ Dataset:     $BQ_DATASET"
echo "  - BQ Table:       $BQ_TABLE"
echo "  - Processor SA:   $PROCESSOR_SA_EMAIL"
echo "  - Invoker SA:     $INVOKER_SA_EMAIL"
echo "--------------------------------------------------------"

# 2. Enable Required APIs
echo "Enabling required Google Cloud APIs..."
gcloud services enable \
  storage.googleapis.com \
  pubsub.googleapis.com \
  run.googleapis.com \
  artifactregistry.googleapis.com \
  bigquery.googleapis.com \
  cloudbuild.googleapis.com \
  iam.googleapis.com \
  --project="$PROJECT_ID"

# Get project number for system service account names
PROJECT_NUMBER=$(gcloud projects describe "$PROJECT_ID" --format="value(projectNumber)")

# 3. Create Custom Service Accounts
echo "Setting up Service Accounts..."
# Service Account for Cloud Run Processor
if gcloud iam service-accounts describe "$PROCESSOR_SA_EMAIL" --project="$PROJECT_ID" >/dev/null 2>&1; then
  echo "  - Service account $PROCESSOR_SA_EMAIL already exists."
else
  echo "  - Creating service account $PROCESSOR_SA..."
  gcloud iam service-accounts create "$PROCESSOR_SA" \
    --display-name="Document Processor Service Account" \
    --project="$PROJECT_ID"
fi

# Service Account for Pub/Sub to invoke Cloud Run
if gcloud iam service-accounts describe "$INVOKER_SA_EMAIL" --project="$PROJECT_ID" >/dev/null 2>&1; then
  echo "  - Service account $INVOKER_SA_EMAIL already exists."
else
  echo "  - Creating service account $INVOKER_SA..."
  gcloud iam service-accounts create "$INVOKER_SA" \
    --display-name="Cloud Run Invoker Service Account" \
    --project="$PROJECT_ID"
fi

# 4. Create Cloud Storage Ingestion Bucket
echo "Creating Cloud Storage bucket..."
if gcloud storage buckets describe "gs://$BUCKET_NAME" --project="$PROJECT_ID" >/dev/null 2>&1; then
  echo "  - Bucket gs://$BUCKET_NAME already exists."
else
  gcloud storage buckets create "gs://$BUCKET_NAME" \
    --location="$REGION" \
    --uniform-bucket-level-access \
    --project="$PROJECT_ID"
  echo "  - Created bucket gs://$BUCKET_NAME"
fi

# Grant Cloud Run Processor SA read permissions on GCS Bucket
echo "Granting storage permissions to Processor service account..."
gcloud storage buckets add-iam-policy-binding "gs://$BUCKET_NAME" \
  --member="serviceAccount:$PROCESSOR_SA_EMAIL" \
  --role="roles/storage.objectViewer" \
  --project="$PROJECT_ID" >/dev/null

# 5. Create BigQuery Dataset and Table
echo "Setting up BigQuery dataset and table..."
if bq show --dataset "${PROJECT_ID}:${BQ_DATASET}" >/dev/null 2>&1; then
  echo "  - Dataset $BQ_DATASET already exists."
else
  bq mk --dataset --location="$REGION" "${PROJECT_ID}:${BQ_DATASET}"
  echo "  - Created dataset $BQ_DATASET"
fi

if bq show "${PROJECT_ID}:${BQ_DATASET}.${BQ_TABLE}" >/dev/null 2>&1; then
  echo "  - Table $BQ_TABLE already exists."
else
  # Root directory of workspace contains bigquery/schema.json
  bq mk --table \
    --schema bigquery/schema.json \
    "${PROJECT_ID}:${BQ_DATASET}.${BQ_TABLE}"
  echo "  - Created table $BQ_TABLE"
fi

# Grant Cloud Run Processor SA write permissions to BigQuery
echo "Granting BigQuery permissions to Processor service account..."
gcloud projects add-iam-policy-binding "$PROJECT_ID" \
  --member="serviceAccount:$PROCESSOR_SA_EMAIL" \
  --role="roles/bigquery.dataEditor" >/dev/null

# 6. Create Pub/Sub Topic
echo "Setting up Pub/Sub Topic..."
if gcloud pubsub topics describe "$TOPIC_NAME" --project="$PROJECT_ID" >/dev/null 2>&1; then
  echo "  - Topic $TOPIC_NAME already exists."
else
  gcloud pubsub topics create "$TOPIC_NAME" --project="$PROJECT_ID"
  echo "  - Created topic $TOPIC_NAME"
fi

# Grant GCS service account permissions to publish to Pub/Sub topic
echo "Granting Pub/Sub publisher permissions to GCS service account..."
GCS_SA="service-${PROJECT_NUMBER}@gs-project-accounts.iam.gserviceaccount.com"
gcloud pubsub topics add-iam-policy-binding "$TOPIC_NAME" \
  --member="serviceAccount:$GCS_SA" \
  --role="roles/pubsub.publisher" \
  --project="$PROJECT_ID" >/dev/null

# 7. Configure Cloud Storage Pub/Sub Notification
echo "Creating GCS notification triggers..."
if gcloud storage buckets notifications list "gs://$BUCKET_NAME" --project="$PROJECT_ID" | grep -q "$TOPIC_NAME"; then
  echo "  - Notification configuration for $TOPIC_NAME already exists on bucket gs://$BUCKET_NAME."
else
  gcloud storage buckets notifications create "gs://$BUCKET_NAME" \
    --topic="$TOPIC_NAME" \
    --event-types="OBJECT_FINALIZE" \
    --project="$PROJECT_ID"
  echo "  - Configured GCS notification trigger to topic $TOPIC_NAME"
fi

# 8. Build and Deploy Cloud Run Processor Service
echo "Deploying Cloud Run service..."
gcloud run deploy document-processor \
  --source ./processor \
  --region="$REGION" \
  --no-allow-unauthenticated \
  --service-account="$PROCESSOR_SA_EMAIL" \
  --set-env-vars="PROJECT_ID=${PROJECT_ID},BQ_DATASET=${BQ_DATASET},BQ_TABLE=${BQ_TABLE}" \
  --project="$PROJECT_ID"

# Get Cloud Run service URL
SERVICE_URL=$(gcloud run services describe document-processor \
  --region="$REGION" \
  --project="$PROJECT_ID" \
  --format="value(status.url)")

echo "  - Cloud Run Service deployed at: $SERVICE_URL"

# 9. Configure Pub/Sub Push Subscription with OIDC Authentication
echo "Granting Cloud Run invoker permissions to Invoker service account..."
# Grant Invoker SA permissions to call Cloud Run service
gcloud run services add-iam-policy-binding document-processor \
  --region="$REGION" \
  --member="serviceAccount:$INVOKER_SA_EMAIL" \
  --role="roles/run.invoker" \
  --project="$PROJECT_ID" >/dev/null

# Grant Pub/Sub system agent permissions to create OIDC tokens using Invoker SA
echo "Granting token creation permissions to Pub/Sub service agent..."
PUBSUB_SA="service-${PROJECT_NUMBER}@gcp-sa-pubsub.iam.gserviceaccount.com"
gcloud iam service-accounts add-iam-policy-binding "$INVOKER_SA_EMAIL" \
  --member="serviceAccount:$PUBSUB_SA" \
  --role="roles/iam.serviceAccountTokenCreator" \
  --project="$PROJECT_ID" >/dev/null

echo "Setting up Pub/Sub subscription..."
if gcloud pubsub subscriptions describe "$SUB_NAME" --project="$PROJECT_ID" >/dev/null 2>&1; then
  echo "  - Subscription $SUB_NAME already exists. Updating endpoint..."
  gcloud pubsub subscriptions update "$SUB_NAME" \
    --push-endpoint="$SERVICE_URL" \
    --push-auth-service-account="$INVOKER_SA_EMAIL" \
    --project="$PROJECT_ID"
else
  echo "  - Creating subscription $SUB_NAME..."
  gcloud pubsub subscriptions create "$SUB_NAME" \
    --topic="$TOPIC_NAME" \
    --push-endpoint="$SERVICE_URL" \
    --push-auth-service-account="$INVOKER_SA_EMAIL" \
    --project="$PROJECT_ID"
fi

echo "========================================================"
echo "Deployment Complete!"
echo "You can test the pipeline using: python scripts/test_cloud.py"
echo "========================================================"
