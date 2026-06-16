# 🚀 DocuStream – Serverless Document Processing Dashboard

![Dashboard](docs/screenshots/dashboard.png)

A cloud-native document processing dashboard built with **Google Cloud Platform**, **BigQuery**, **Python**, and **Streamlit**.

---

## 📌 Project Overview

DocuStream demonstrates a serverless document-processing workflow where metadata is collected, stored, analyzed, and visualized through Google Cloud services.

### Features

* 📄 Process document metadata
* 🔎 Search documents by filename
* 🏷️ Filter documents by tags
* 📊 Analyze processing statistics
* ☁️ Read data directly from BigQuery
* ⚡ Display near real-time dashboard metrics

---

## 🏗️ Architecture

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

## 🛠️ Tech Stack

| Category        | Technologies          |
| --------------- | --------------------- |
| Language        | Python                |
| Dashboard       | Streamlit             |
| Database        | BigQuery              |
| Cloud           | Google Cloud Platform |
| Data Processing | Pandas                |
| Version Control | Git & GitHub          |

---

## 📊 Dashboard Preview

The dashboard displays:

* Total processed files
* Total word count
* Average document length
* Top category tags
* Search and filtering functionality

---

## 🚀 How To Run

### Clone repository

```bash
git clone https://github.com/Yeromenko-Kateryna/google-cloud-document-dashboard.git
```

### Install dependencies

```bash
pip install -r dashboard/requirements.txt
```

### Authenticate Google Cloud

```bash
gcloud auth application-default login
```

### Run dashboard

```bash
streamlit run dashboard/app.py
```

---

## 📈 Future Improvements

* OCR integration with Document AI
* Cloud Storage triggers
* Cloud Functions automation
* AI-powered document classification
* Production deployment on Cloud Run

---

## 👩‍💻 Author

Kateryna Yeromenko

Computer Science Graduate | QA Automation & Cloud Technologies
