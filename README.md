\# DocuStream - Serverless Document Processing Dashboard



\## Project Overview



DocuStream is a cloud-native document processing dashboard built with Python, Streamlit, and Google BigQuery.



The project demonstrates how document metadata can be collected, stored, analyzed, and visualized using a serverless architecture on Google Cloud Platform.



The dashboard allows users to:



\* View processed documents

\* Search documents by filename

\* Filter documents by tags

\* Analyze document statistics

\* Display processing metrics in real time

\* Read data directly from Google BigQuery



\---



\## Architecture



```text

User Upload

&#x20;     ↓

Cloud Storage

&#x20;     ↓

Cloud Function

&#x20;     ↓

OCR / AI Processing

&#x20;     ↓

BigQuery

&#x20;     ↓

Streamlit Dashboard

```



Current implementation uses mock document metadata loaded into BigQuery for demonstration purposes.



\---



\## Tech Stack



\### Backend



\* Python 3

\* Pandas



\### Cloud



\* Google Cloud Platform

\* Google BigQuery

\* Google Cloud CLI



\### Frontend



\* Streamlit



\### Data



\* JSON

\* BigQuery Tables



\---



\## Features



\### ETL Pipeline



A Python ETL script loads metadata from JSON into Google BigQuery.



```text

mock\_metadata.json

&#x20;     ↓

load\_mock\_to\_bigquery.py

&#x20;     ↓

BigQuery

```



\### Dashboard



\* Interactive metrics

\* Document registry

\* Tag filtering

\* Filename search

\* Word count filtering

\* BigQuery integration



\---



\## Project Structure



```text

google-cloud-serverless-app



├── dashboard/

│   └── app.py

│

├── scripts/

│   └── load\_mock\_to\_bigquery.py

│

├── processor/

│

├── bigquery/

│

├── mock\_metadata.json

│

├── README.md

│

└── deploy.sh

```



\---



\## How To Run



\### 1. Create Virtual Environment



```bash

python -m venv venv

```



\### 2. Activate Environment



```bash

venv\\Scripts\\activate

```



\### 3. Install Dependencies



```bash

pip install -r dashboard/requirements.txt

```



\### 4. Authenticate Google Cloud



```bash

gcloud auth application-default login

```



\### 5. Load Data Into BigQuery



```bash

python scripts/load\_mock\_to\_bigquery.py

```



\### 6. Start Dashboard



```bash

streamlit run dashboard/app.py

```



\---



\## Screenshots



Dashboard screenshot:



```text

docs/screenshots/dashboard.png

```



\---



\## Future Improvements



\* Cloud Storage integration

\* OCR processing pipeline

\* Cloud Functions automation

\* AI document classification

\* Real-time event processing

\* BigQuery analytics reports



\---



\## Author



Kateryna Yeromenko



Google Cloud • Python • QA Automation • Data Analytics



