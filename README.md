# DocuStream - Serverless Document Processing Dashboard

Cloud-native document processing dashboard built with Python, Streamlit, Google Cloud Platform and BigQuery.

This project demonstrates how document metadata can be collected, stored, processed and visualized using a serverless architecture.

---

## Project Goal

The goal of this project is to gain hands-on experience with:

* Google Cloud Platform
* BigQuery
* Streamlit dashboards
* Cloud-based data processing
* ETL pipelines
* Git and GitHub workflow

The project covers:

* Document metadata ingestion
* BigQuery integration
* Dashboard visualization
* Data filtering and search
* Statistics generation
* Cloud authentication setup

---

## Technologies

* Python
* Streamlit
* Pandas
* Google Cloud Platform
* BigQuery
* Google Cloud CLI
* Git
* GitHub

---

## Architecture

```text
User Upload
    │
    ▼
Cloud Storage
    │
    ▼
Cloud Function
    │
    ▼
OCR / AI Processing
    │
    ▼
BigQuery
    │
    ▼
Streamlit Dashboard
```

---

## Dashboard Features

The dashboard provides:

* Processed files overview
* Total word count statistics
* Average document length
* Top category tracking
* Filename search
* Tag filtering
* Word count filtering
* BigQuery integration

---

## Dashboard Screenshot

![Dashboard](docs/screenshots/dashboard.png)

---

## ETL Data Loading

The project includes an ETL script that loads document metadata from JSON into BigQuery.

Run:

```bash
python scripts/load_mock_to_bigquery.py
```

Example output:

```text
BigQuery load completed successfully.
Project: gen-lang-client-0906575824
Table: gen-lang-client-0906575824.document_pipeline.metadata
Rows loaded: 5
```

---

## Querying BigQuery

Example query:

```sql
SELECT
    filename,
    date,
    tags,
    word_count,
    processed_at
FROM `gen-lang-client-0906575824.document_pipeline.metadata`
```

---

## Running the Dashboard

Install dependencies:

```bash
pip install -r dashboard/requirements.txt
```

Authenticate:

```bash
gcloud auth application-default login
```

Run dashboard:

```bash
streamlit run dashboard/app.py
```

Open:

```text
http://localhost:8501
```

---

## Repository Structure

```text
google-cloud-document-dashboard
│
├── bigquery/
│   └── schema.json
│
├── dashboard/
│   ├── app.py
│   └── requirements.txt
│
├── processor/
│   ├── main.py
│   ├── Dockerfile
│   └── requirements.txt
│
├── scripts/
│   ├── load_mock_to_bigquery.py
│   ├── setup_bq.py
│   ├── test_cloud.py
│   └── test_local.py
│
├── docs/
│   └── screenshots/
│       └── dashboard.png
│
├── mock_metadata.json
├── deploy.sh
└── README.md
```

---

## Learning Outcomes

Through this project I gained practical experience with:

* Google Cloud CLI
* BigQuery datasets and tables
* Cloud authentication
* ETL processes
* Data visualization
* Streamlit dashboards
* Cloud-based analytics
* Git version control
* GitHub workflow

---

## Future Improvements

* OCR integration with Document AI
* Cloud Storage triggers
* Cloud Functions automation
* Cloud Run deployment
* AI-powered document classification
* Real-time document processing
