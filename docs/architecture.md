# Architecture

This document separates the repository's demonstrated data flow, its configured cloud deployment path, and future processing enhancements.

## Current / Demonstrated Flow

The dashboard can load synthetic records from `mock_metadata.json` directly, or query BigQuery when credentials and the BigQuery client are available. The BigQuery loader uses the same metadata model.

```text
mock_metadata.json
       |
       +------------------------------+
       |                              |
       v                              v
BigQuery loading script        Dashboard local fallback
       |                              |
       v                              |
BigQuery ----------------------------+
       |
       v
Streamlit dashboard
       |
       v
Search, filters, and metadata metrics
```

This is the primary demo path. The source records are mock metadata, not evidence of real OCR processing.

## Configured Cloud Deployment Flow

`deploy.sh`, the processor Dockerfile, and `processor/main.py` configure the following event-driven processing path:

```text
Document upload
       |
       v
Cloud Storage bucket
       |
       v
Pub/Sub notification and authenticated push subscription
       |
       v
Cloud Run Flask processor
       |
       v
Metadata generation and BigQuery insert path
       |
       v
BigQuery
       |
       v
Streamlit dashboard
```

The repository includes deployment automation for this path, including Cloud Storage, Pub/Sub, IAM, BigQuery, and Cloud Run configuration. A successful deployed runtime is not independently verifiable from repository contents.

The processor derives word-count and frequent-word metadata for `.txt` files. For PDFs and image files, it generates simulated metadata; it does not run a real OCR service.

## Future Processing Enhancements

The following capabilities are intentionally outside the current implementation:

- Real OCR or Google Document AI integration
- AI-assisted document classification
- Replacing simulated non-text metadata extraction
- CI for local validation

Cloud Functions are not part of the current implementation or configured cloud deployment path.
