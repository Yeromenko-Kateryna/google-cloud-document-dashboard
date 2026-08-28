# DocuStream — Document Metadata Dashboard

A Python and Streamlit document metadata dashboard backed by BigQuery, with a Cloud Run-oriented processing prototype for event-driven document ingestion.

The current implementation includes metadata loading, dashboard analytics, a local mock-data fallback, containerized processing, Google Cloud deployment automation, and local/cloud integration test scripts. It is a supporting portfolio project for QA Automation and AI/Cloud-oriented roles.

## Tech Stack

**Application and data:** Python, Streamlit, Pandas, Flask, Google BigQuery.

**Cloud deployment path:** Google Cloud Storage, Google Pub/Sub, Google Cloud Run, Google Cloud CLI, Docker, and Gunicorn.

**Version control:** Git and GitHub.

Cloud Functions, real OCR, Document AI, AI classification, and real-time streaming are not part of the current implementation.

## Current Implementation

- A Streamlit dashboard that queries BigQuery when a client and credentials are available.
- A local fallback to `mock_metadata.json` when BigQuery cannot be used or `MOCK_DASHBOARD=true` is set.
- A mock metadata loader that creates BigQuery rows from JSON data.
- Dashboard metrics, filename search, tag filtering, word-count filtering, and a tabular metadata view.
- A Flask HTTP processor that accepts Pub/Sub-style push payloads.
- Text metadata extraction for `.txt` content: word count and frequent-word tags.
- Simulated metadata for non-text files.
- A container definition and deployment script for a Cloud Run processing path.

Repository code and configuration demonstrate these components. A successful live Google Cloud deployment is not independently verifiable from repository contents.

## Architecture

### Current / demonstration flow

```text
mock_metadata.json
       |
       v
BigQuery loader or dashboard fallback
       |
       v
BigQuery or local DataFrame
       |
       v
Streamlit dashboard
```

### Configured cloud deployment flow

The repository includes configuration and deployment automation for the following path. It is not a claim that the path is currently deployed.

```text
Document upload
       |
       v
Cloud Storage
       |
       v
Pub/Sub
       |
       v
Cloud Run processor
       |
       v
BigQuery
       |
       v
Streamlit dashboard
```

Cloud Functions are not used by this repository.

## Dashboard Features

- Processed document count
- Total word count
- Average word count
- Most frequent tag
- Filename search
- Tag filtering
- Minimum word-count filtering
- Tabular metadata display
- BigQuery data source with a local mock-data fallback

## Data Flow

### Local / demonstration path

`mock_metadata.json` can be loaded into BigQuery by a loader script, or used directly by the dashboard as a local fallback.

### Cloud processor path

A Cloud Storage event can be delivered as a Pub/Sub push message to the Flask processor deployed to Cloud Run. The processor generates metadata and has a BigQuery insert path. This flow is provided as deployment configuration; live execution is unverified in the repository.

## Dashboard Screenshot

![Document Metadata Dashboard](docs/screenshots/dashboard.png)

The screenshot shows the dashboard connected to BigQuery. It is a visual demonstration, not independently verifiable evidence of a currently deployed environment.

## BigQuery Data Model

The canonical model is defined in [`bigquery/schema.json`](bigquery/schema.json).

| Field | BigQuery type | Mode |
|---|---|---|
| `filename` | STRING | REQUIRED |
| `date` | TIMESTAMP | REQUIRED |
| `tags` | STRING | REPEATED |
| `word_count` | INTEGER | REQUIRED |
| `processed_at` | TIMESTAMP | REQUIRED |

`tags` is stored as an array, for example `["finance", "annual", "report"]`. The mock loader and processor both use this list-valued representation; the dashboard normalizes list-valued tags for filtering and display.

## Mock Data and Processing Scope

`mock_metadata.json` contains synthetic document-metadata records used for local demonstration and BigQuery loading.

For `.txt` objects, the processor reads text content, calculates a word count, and derives frequent-word tags. Real OCR is not implemented in the current version. For PDFs and image files, the processor generates simulated metadata so the cloud-processing and dashboard flow can be exercised without an external OCR service.

AI-based document classification is not implemented.

## Cloud Deployment Architecture

The repository includes deployment automation in `deploy.sh` for:

- enabling required Google Cloud APIs;
- creating a Cloud Storage bucket;
- creating a BigQuery dataset and table;
- creating a Pub/Sub topic and Cloud Storage notification;
- creating service accounts and IAM bindings;
- deploying the processor to Cloud Run; and
- configuring an authenticated Pub/Sub push subscription.

This is a documented deployment path. It does not prove that a cloud environment is currently deployed or passing end-to-end tests.

## Testing

`scripts/test_local.py` is a local processor smoke/integration script. In mock GCP mode, it checks:

- the health endpoint;
- simulated text-document event handling;
- simulated PDF event handling; and
- ignored non-finalize events.

`scripts/test_cloud.py` is a cloud end-to-end integration test script for an already deployed environment. It uploads test text and PDF objects to Cloud Storage, polls BigQuery for resulting rows, and attempts test-object cleanup. No committed test result proves a successful cloud execution.

## Run Locally

From the repository root:

```bash
python -m venv .venv
```

Activate the environment:

```bash
# PowerShell
.\.venv\Scripts\Activate.ps1

# macOS/Linux
source .venv/bin/activate
```

Install dashboard dependencies and start Streamlit:

```bash
pip install -r dashboard/requirements.txt
streamlit run dashboard/app.py
```

When BigQuery credentials or connectivity are unavailable, the dashboard falls back to local mock metadata. Set `MOCK_DASHBOARD=true` to force that mode.

To run the local processor check, install the processor dependencies first:

```bash
pip install -r processor/requirements.txt
python scripts/test_local.py
```

## Cloud Deployment

Cloud deployment requires an authenticated Google Cloud CLI, a configured billing-enabled project, and permission to create the resources used by `deploy.sh`.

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

After deployment, `scripts/test_cloud.py` additionally requires `PROJECT_ID` and access to the deployed Cloud Storage, Pub/Sub, Cloud Run, and BigQuery resources. Do not run it against an environment where creating and deleting test objects is not permitted.

## Repository Structure

```text
dashboard/          Streamlit dashboard
processor/          Flask processor and container definition
bigquery/           Canonical BigQuery schema
scripts/            BigQuery setup/loading and validation scripts
docs/               Architecture notes and dashboard screenshot
deploy.sh           Google Cloud deployment automation
mock_metadata.json  Synthetic metadata for local demonstration
README.md           Project documentation
```

## Engineering Practices Demonstrated

- Separation of dashboard, processor, schema, scripts, and deployment responsibilities
- Environment-based cloud configuration
- Schema-driven BigQuery metadata storage
- Local mock-data fallback
- Containerized HTTP processing
- Event-driven cloud deployment configuration
- Local processor smoke/integration checks
- Cloud E2E integration test scripting with test-resource cleanup
- Explicit separation of implemented, simulated, and configured capabilities

## Current Limitations

- Real OCR is not implemented.
- PDF and image metadata is simulated.
- AI-based document classification is not implemented.
- Successful live cloud deployment is not independently verifiable from repository contents.
- The dashboard is a prototype and supporting portfolio implementation, not a production monitoring system.

## What I Learned

- Modeling document metadata in BigQuery
- Building Streamlit analytics around cloud-backed data
- Structuring an event-driven Cloud Run processing path
- Configuring Cloud Storage, Pub/Sub, BigQuery, and IAM resources
- Validating processor behavior with local and cloud E2E test scripts
- Separating prototype simulation from production-capability claims

## Project Status

Completed supporting portfolio project.

The current scope includes a Streamlit metadata dashboard, BigQuery integration, a local mock-data fallback, mock metadata loading, a Flask processor, text metadata extraction, simulated non-text processing, a Dockerized Cloud Run service, GCS/Pub/Sub deployment configuration, local processor validation, and a cloud E2E integration test script.

## Author

Kateryna Yeromenko
GitHub: [Yeromenko-Kateryna](https://github.com/Yeromenko-Kateryna)
