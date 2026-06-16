\# Architecture



```text

User / Document

&#x20;       │

&#x20;       ▼

mock\_metadata.json

&#x20;       │

&#x20;       ▼

load\_mock\_to\_bigquery.py

&#x20;       │

&#x20;       ▼

Google BigQuery

(document\_pipeline.metadata)

&#x20;       │

&#x20;       ▼

Streamlit Dashboard

&#x20;       │

&#x20;       ▼

Search / Filters / Analytics

```



Future Architecture



```text

User Upload

&#x20;       │

&#x20;       ▼

Google Cloud Storage

&#x20;       │

&#x20;       ▼

Cloud Run Processor

&#x20;       │

&#x20;       ▼

OCR / AI Processing

&#x20;       │

&#x20;       ▼

BigQuery

&#x20;       │

&#x20;       ▼

Streamlit Dashboard

```



