# DocuStream — Document Metadata Dashboard

This repository contains a Python and Streamlit document metadata dashboard backed by BigQuery, with a Cloud Run-oriented processing prototype for event-driven document ingestion.

The project demonstrates practical QA Automation and AI/Cloud-oriented skills: metadata processing, dashboard analytics, schema-driven storage, local fallback behaviour, containerized services, event-driven Google Cloud configuration, integration-test scripting, and evidence-bounded technical documentation.

---

## Tech Stack

- Python
- Streamlit
- Pandas
- Flask
- Google BigQuery
- Google Cloud Storage
- Google Pub/Sub
- Google Cloud Run
- Google Cloud CLI
- Docker
- Gunicorn
- Git and GitHub

Cloud Functions, real OCR, Document AI, AI classification, and real-time streaming are not part of the current implementation.

---

## Project Architecture

The supported local demonstration path uses synthetic metadata and can run without an active Google Cloud connection:

```text
mock_metadata.json
  -> BigQuery loader or local fallback
  -> BigQuery table or local DataFrame
  -> Streamlit dashboard
```

The repository also includes configuration and deployment automation for a cloud-oriented processing path:

```text
Document upload
  -> Cloud Storage
  -> Pub/Sub push event
  -> Cloud Run processor
  -> BigQuery
  -> Streamlit dashboard
```

The cloud flow is a configured deployment path. Repository contents do not independently prove that a live environment is currently deployed or passing end-to-end tests.

See [Architecture Notes](docs/architecture.md) and the canonical [BigQuery Schema](bigquery/schema.json).

---

## Features

- Queries document metadata from BigQuery when a client and credentials are available
- Falls back to `mock_metadata.json` when BigQuery is unavailable or `MOCK_DASHBOARD=true` is set
- Loads synthetic JSON metadata into BigQuery
- Displays processed-document, total-word-count, average-word-count, and most-frequent-tag metrics
- Supports filename search, tag filtering, and minimum word-count filtering
- Presents metadata in a tabular dashboard view
- Accepts Pub/Sub-style push payloads through a Flask HTTP processor
- Extracts word counts and frequent-word tags from `.txt` content
- Generates simulated metadata for non-text files
- Provides a container definition and Cloud Run deployment automation

---

## Dashboard Behaviour

The Streamlit dashboard uses BigQuery as its primary data source when the required client and credentials are available. When the cloud connection cannot be used, the application loads the committed synthetic metadata into a local Pandas DataFrame.

Set `MOCK_DASHBOARD=true` to force the local demonstration mode.

### Dashboard Screenshot

![Document Metadata Dashboard](docs/screenshots/dashboard.png)

The screenshot shows the dashboard connected to BigQuery. It is a visual demonstration, not independently verifiable evidence of a currently deployed environment.

---

## BigQuery Data Model

The canonical model is defined in [`bigquery/schema.json`](bigquery/schema.json).

| Field | BigQuery type | Mode |
| --- | --- | --- |
| `filename` | STRING | REQUIRED |
| `date` | TIMESTAMP | REQUIRED |
| `tags` | STRING | REPEATED |
| `word_count` | INTEGER | REQUIRED |
| `processed_at` | TIMESTAMP | REQUIRED |

`tags` is stored as an array, for example `["finance", "annual", "report"]`. The mock loader and processor both use this list-valued representation, while the dashboard normalizes tags for filtering and display.

---

## Processing Scope

`mock_metadata.json` contains synthetic document-metadata records for local demonstration and BigQuery loading.

For `.txt` objects, the processor:

- reads the text content;
- calculates the word count;
- derives frequent-word tags; and
- prepares a metadata row for the BigQuery insert path.

For PDF and image objects, the processor generates simulated metadata so the configured cloud-processing and dashboard flow can be exercised without an external OCR service.

Real OCR and AI-based document classification are not implemented.

---

## Cloud Deployment Configuration

The repository includes `deploy.sh`, which automates configuration for:

- required Google Cloud APIs;
- a Cloud Storage bucket;
- a BigQuery dataset and table;
- a Pub/Sub topic and Cloud Storage notification;
- service accounts and IAM bindings;
- a Cloud Run processor deployment; and
- an authenticated Pub/Sub push subscription.

This automation documents and configures the intended deployment path. It does not by itself prove that a cloud environment is currently deployed.

Cloud Functions are not used by this repository.

---

## Automated Test Coverage

The repository contains separate scripts for local processor validation and cloud end-to-end execution.

### Local Processor Checks

`scripts/test_local.py` runs smoke and integration checks in mock GCP mode for:

- the health endpoint;
- simulated text-document event handling;
- simulated PDF event handling; and
- ignored non-finalize events.

### Cloud End-to-End Script

`scripts/test_cloud.py` targets an already deployed environment. It:

- uploads test text and PDF objects to Cloud Storage;
- polls BigQuery for the resulting rows; and
- attempts cleanup of the test objects.

No committed test result proves a successful cloud execution. The cloud script requires access to the deployed resources and must not be run where creating and deleting test objects is not permitted.

---

## Run Locally

Create and activate a virtual environment from the repository root:

```bash
python -m venv .venv
```

```powershell
# PowerShell
.\.venv\Scripts\Activate.ps1
```

```bash
# macOS/Linux
source .venv/bin/activate
```

Install the dashboard dependencies and start Streamlit:

```bash
pip install -r dashboard/requirements.txt
streamlit run dashboard/app.py
```

Install the processor dependencies and run the local processor checks:

```bash
pip install -r processor/requirements.txt
python scripts/test_local.py
```

---

## Cloud Deployment

Cloud deployment requires an authenticated Google Cloud CLI, a billing-enabled project, and permission to create the resources used by `deploy.sh`.

```bash
export PROJECT_ID="your-gcp-project-id"
export REGION="us-central1"                 # optional
export BQ_DATASET="document_pipeline"       # optional
export BQ_TABLE="metadata"                  # optional
export BUCKET_NAME="your-ingestion-bucket"  # optional
bash deploy.sh
```

PowerShell users can set the required project with:

```powershell
$env:PROJECT_ID = "your-gcp-project-id"
```

After deployment, `scripts/test_cloud.py` additionally requires access to the deployed Cloud Storage, Pub/Sub, Cloud Run, and BigQuery resources.

---

## Repository Structure

```text
dashboard/          Streamlit dashboard
processor/          Flask processor and container definition
bigquery/           Canonical BigQuery schema
scripts/            BigQuery setup, loading, and validation scripts
docs/               Architecture notes and dashboard screenshot
deploy.sh           Google Cloud deployment automation
mock_metadata.json  Synthetic metadata for local demonstration
README.md           Project documentation
```

---

## Quality Practices Demonstrated

- Separation of dashboard, processor, schema, scripts, and deployment responsibilities
- Environment-based cloud configuration
- Schema-driven BigQuery metadata storage
- Local mock-data fallback for reproducible demonstration
- Containerized HTTP processing
- Event-driven cloud deployment configuration
- Local processor smoke and integration checks
- Cloud end-to-end test scripting with test-resource cleanup
- Explicit separation of implemented, simulated, configured, and unverified capabilities
- Evidence-bounded documentation of cloud behaviour

---

## What I Learned

- How to model document metadata in BigQuery
- How to build Streamlit analytics around cloud-backed data
- How to implement a local fallback for cloud-dependent dashboard behaviour
- How to structure an event-driven Cloud Run processing path
- How to configure Cloud Storage, Pub/Sub, BigQuery, Cloud Run, and IAM resources
- How to validate processor behaviour with local and cloud integration-test scripts
- How to separate prototype simulation from production-capability claims
- How to document cloud deployment paths without overstating execution evidence

---

## Project Status

Completed supporting portfolio project.

The current repository includes:

- Streamlit document metadata dashboard
- BigQuery integration and canonical schema
- local mock-data fallback
- synthetic metadata loader
- Flask event processor
- text metadata extraction
- simulated non-text processing
- Dockerized Cloud Run service configuration
- Cloud Storage and Pub/Sub deployment automation
- local processor validation script
- cloud end-to-end integration script

Current limitations:

- real OCR is not implemented;
- PDF and image metadata is simulated;
- AI-based document classification is not implemented;
- successful live cloud deployment is not independently verifiable from repository contents;
- no committed result proves successful cloud end-to-end execution;
- the dashboard is a supporting portfolio prototype, not a production monitoring system.

---

## Author

Kateryna Yeromenko

GitHub: [Yeromenko-Kateryna](https://github.com/Yeromenko-Kateryna)
