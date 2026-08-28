import json
import os
import sys
from google.cloud import bigquery
from google.api_core.exceptions import Conflict

# Configurations
PROJECT_ID = os.environ.get("PROJECT_ID")
DATASET_NAME = os.environ.get("BQ_DATASET", "document_pipeline")
TABLE_NAME = os.environ.get("BQ_TABLE", "metadata")
REGION = os.environ.get("REGION", "us-central1")

def main():
    if not PROJECT_ID:
        print("Error: PROJECT_ID environment variable must be set.")
        print("For example: export PROJECT_ID=your-gcp-project-id")
        sys.exit(1)

    print(f"=== BigQuery Initializer & Data Loader ===")
    print(f"Target Project ID: {PROJECT_ID}")
    print(f"Target Dataset:    {DATASET_NAME}")
    print(f"Target Table:      {TABLE_NAME}")
    print(f"Location:          {REGION}")
    print("------------------------------------------")

    # Initialize BigQuery Client
    try:
        client = bigquery.Client(project=PROJECT_ID)
    except Exception as e:
        print(f"Error initializing BigQuery client: {e}")
        print("Please verify you are logged in (gcloud auth application-default login).")
        sys.exit(1)

    # 1. Create Dataset if not exists
    dataset_id = f"{PROJECT_ID}.{DATASET_NAME}"
    dataset_ref = bigquery.Dataset(dataset_id)
    dataset_ref.location = REGION

    try:
        print(f"Creating dataset {dataset_id}...")
        dataset = client.create_dataset(dataset_ref, timeout=30)
        print(f"✔ Dataset {dataset.dataset_id} created successfully.")
    except Conflict:
        print(f"✔ Dataset {dataset_id} already exists.")
    except Exception as e:
        print(f"Failed to create dataset: {e}")
        sys.exit(1)

    # 2. Define schema and Create Table if not exists
    table_id = f"{dataset_id}.{TABLE_NAME}"
    
    # Read schema from bigquery/schema.json
    schema_path = os.path.join(os.path.dirname(__file__), "..", "bigquery", "schema.json")
    if not os.path.exists(schema_path):
        print(f"Error: Schema file not found at {schema_path}")
        sys.exit(1)
        
    with open(schema_path, "r") as f:
        schema_json = json.load(f)
        
    schema = []
    for field in schema_json:
        schema.append(
            bigquery.SchemaField(
                name=field["name"],
                field_type=field["type"],
                mode=field.get("mode", "NULLABLE")
            )
        )

    table_ref = bigquery.Table(table_id, schema=schema)
    try:
        print(f"Creating table {table_id}...")
        table = client.create_table(table_ref, timeout=30)
        print(f"✔ Table {table.table_id} created successfully.")
    except Conflict:
        print(f"✔ Table {table_id} already exists.")
        table = client.get_table(table_id)
    except Exception as e:
        print(f"Failed to create table: {e}")
        sys.exit(1)

    # 3. Load data from mock_metadata.json
    mock_path = os.path.join(os.path.dirname(__file__), "..", "mock_metadata.json")
    if not os.path.exists(mock_path):
        print(f"Error: Mock metadata file not found at {mock_path}")
        sys.exit(1)

    with open(mock_path, "r") as f:
        mock_data = json.load(f)

    # Map the JSON keys (e.g. date -> upload_date is handled inside app, BQ schema wants "date")
    # Our bigquery/schema.json has: filename, date, tags, word_count, processed_at
    # Let's verify each object matches this format
    bq_records = []
    for record in mock_data:
        bq_records.append({
            "filename": record["filename"],
            "date": record["date"],
            "tags": record["tags"],
            "word_count": record["word_count"],
            "processed_at": record["processed_at"]
        })

    print(f"Loading {len(bq_records)} mock records into {table_id}...")
    job_config = bigquery.LoadJobConfig(
        write_disposition=bigquery.WriteDisposition.WRITE_APPEND
    )

    try:
        load_job = client.load_table_from_json(
            bq_records,
            table_ref,
            job_config=job_config
        )
        # Wait for the load job to complete
        load_job.result()
        print(f"✔ Successfully loaded mock data into BigQuery table!")
    except Exception as e:
        print(f"Failed to load data into BigQuery: {e}")
        sys.exit(1)

    print("\n=== Setup Complete! ===")

if __name__ == "__main__":
    main()
