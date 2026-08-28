import json
import os
from google.cloud import bigquery


PROJECT_ID = os.environ.get("PROJECT_ID")
DATASET_NAME = "document_pipeline"
TABLE_NAME = "metadata"
MOCK_FILE = "mock_metadata.json"


def normalize_tags(tags):
    if tags is None:
        return []

    if isinstance(tags, list):
        return [str(tag).strip() for tag in tags if str(tag).strip()]

    if isinstance(tags, str):
        return [tag.strip() for tag in tags.split(",") if tag.strip()]

    return [str(tags).strip()] if str(tags).strip() else []


def normalize_row(item):
    return {
        "filename": item.get("filename", ""),
        "date": item.get("date") or item.get("upload_date") or item.get("uploaded_at"),
        "tags": normalize_tags(item.get("tags", "")),
        "word_count": int(item.get("word_count", 0)),
        "processed_at": item.get("processed_at"),
    }


def main():
    if not PROJECT_ID:
        raise EnvironmentError(
            "PROJECT_ID must be set. For example: "
            "export PROJECT_ID=your-gcp-project-id"
        )

    if not os.path.exists(MOCK_FILE):
        raise FileNotFoundError(f"File not found: {MOCK_FILE}")

    with open(MOCK_FILE, "r", encoding="utf-8") as file:
        raw_data = json.load(file)

    rows = [normalize_row(item) for item in raw_data]

    client = bigquery.Client(project=PROJECT_ID)
    table_id = f"{PROJECT_ID}.{DATASET_NAME}.{TABLE_NAME}"

    job_config = bigquery.LoadJobConfig(
        write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE,
        schema=[
            bigquery.SchemaField("filename", "STRING"),
            bigquery.SchemaField("date", "TIMESTAMP"),
            bigquery.SchemaField("tags", "STRING", mode="REPEATED"),
            bigquery.SchemaField("word_count", "INTEGER"),
            bigquery.SchemaField("processed_at", "TIMESTAMP"),
        ],
    )

    load_job = client.load_table_from_json(
        rows,
        table_id,
        job_config=job_config,
    )

    load_job.result()

    table = client.get_table(table_id)

    print("BigQuery load completed successfully.")
    print(f"Project: {PROJECT_ID}")
    print(f"Table: {table_id}")
    print(f"Rows loaded: {table.num_rows}")


if __name__ == "__main__":
    main()
