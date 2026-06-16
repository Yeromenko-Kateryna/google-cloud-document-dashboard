import datetime
import os
import sys
import time
from google.cloud import storage
from google.cloud import bigquery

# Retrieve configurations from environment or default to common names
PROJECT_ID = os.environ.get("PROJECT_ID")
BUCKET_NAME = os.environ.get("BUCKET_NAME")
BQ_DATASET = os.environ.get("BQ_DATASET", "document_pipeline")
BQ_TABLE = os.environ.get("BQ_TABLE", "metadata")

def main():
    print("=== Starting Cloud Pipeline E2E Integration Test ===")
    
    # 1. Validation of parameters
    if not PROJECT_ID:
        print("Error: PROJECT_ID environment variable must be set.")
        print("Please run: export PROJECT_ID=$(gcloud config get-value project)")
        sys.exit(1)
        
    actual_bucket_name = BUCKET_NAME or f"{PROJECT_ID}-document-ingest"
    print(f"Project ID: {PROJECT_ID}")
    print(f"GCS Bucket: {actual_bucket_name}")
    print(f"BigQuery Table: {PROJECT_ID}.{BQ_DATASET}.{BQ_TABLE}")

    # Initialize Google Cloud Clients
    try:
        storage_client = storage.Client(project=PROJECT_ID)
        bigquery_client = bigquery.Client(project=PROJECT_ID)
    except Exception as e:
        print(f"Failed to initialize GCP clients. Make sure you are authenticated (gcloud auth application-default login). Error: {e}")
        sys.exit(1)

    # Check GCS bucket exists
    try:
        bucket = storage_client.get_bucket(actual_bucket_name)
    except Exception as e:
        print(f"Error accessing bucket '{actual_bucket_name}': {e}")
        print("Please verify the resources are deployed and the name is correct.")
        sys.exit(1)

    # 2. Prepare test files
    timestamp = datetime.datetime.utcnow().strftime("%Y%m%d%H%M%S")
    txt_filename = f"test_{timestamp}.txt"
    pdf_filename = f"test_{timestamp}.pdf"

    # Text file content with specific words for tag extraction
    # "cloud", "serverless", "pipeline", "gcloud" are all >= 5 chars
    txt_content = (
        "This is a test document to verify the serverless document processing pipeline. "
        "We are deploying serverless components on Google Cloud. "
        "The pipeline triggers using Pub/Sub notifications. "
        "Let's see if the cloud service performs text analysis correctly."
    )

    # 3. Upload files to GCS
    print(f"\nUploading {txt_filename} to bucket...")
    txt_blob = bucket.blob(txt_filename)
    txt_blob.upload_from_string(txt_content, content_type="text/plain")
    print(f"OK - Uploaded {txt_filename} (Size: {len(txt_content)} bytes)")

    print(f"\nUploading {pdf_filename} to bucket...")
    pdf_blob = bucket.blob(pdf_filename)
    # Upload dummy binary data
    pdf_blob.upload_from_string(b"%PDF-1.4 mock pdf body data", content_type="application/pdf")
    print(f"OK - Uploaded {pdf_filename}")

    # 4. Poll BigQuery for results
    print("\nWaiting for pipeline triggers and BigQuery streaming inserts (polling BQ)...")
    max_attempts = 12
    wait_interval = 5
    found_txt = False
    found_pdf = False

    query = f"""
        SELECT filename, date, tags, word_count, processed_at
        FROM `{PROJECT_ID}.{BQ_DATASET}.{BQ_TABLE}`
        WHERE filename IN ('{txt_filename}', '{pdf_filename}')
        ORDER BY processed_at DESC
    """

    for attempt in range(1, max_attempts + 1):
        print(f"Attempt {attempt}/{max_attempts}: Querying BigQuery...")
        try:
            query_job = bigquery_client.query(query)
            results = list(query_job.result())
            
            for row in results:
                if row.filename == txt_filename:
                    found_txt = True
                    print(f"  -> Found metadata for {txt_filename}:")
                    print(f"    - Word Count: {row.word_count}")
                    print(f"    - Tags: {row.tags}")
                    print(f"    - Processed At: {row.processed_at}")
                elif row.filename == pdf_filename:
                    found_pdf = True
                    print(f"  -> Found metadata for {pdf_filename} (Non-text file):")
                    print(f"    - Word Count: {row.word_count}")
                    print(f"    - Tags: {row.tags}")
                    print(f"    - Processed At: {row.processed_at}")

            if found_txt and found_pdf:
                print("\nSUCCESS - Both files successfully processed by the pipeline and streamed to BigQuery!")
                break
        except Exception as e:
            print(f"  (Query error: {e}, will retry)")
            
        time.sleep(wait_interval)
    else:
        print("\nERROR - Timeout reached. Pipeline metadata did not appear in BigQuery in time.")
        print("Please check Cloud Run logs for errors:")
        print(f"gcloud logging read \"resource.type=cloud_run_revision AND resource.labels.service_name=document-processor\" --limit 30")
        sys.exit(1)

    # 5. Clean up GCS test objects
    print("\nCleaning up test files from GCS...")
    try:
        txt_blob.delete()
        pdf_blob.delete()
        print("OK - Deleted test files from GCS.")
    except Exception as e:
        print(f"Warning: Failed to delete test files from GCS: {e}")

    print("\n=== Cloud E2E Integration Test Completed Successfully! ===")

if __name__ == "__main__":
    main()
