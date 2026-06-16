import base64
import collections
import datetime
import json
import logging
import os
import re
import sys

from flask import Flask, request, jsonify

# Configure logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

app = Flask(__name__)

# Environment Configuration
PROJECT_ID = os.environ.get("PROJECT_ID")
BQ_DATASET = os.environ.get("BQ_DATASET", "document_pipeline")
BQ_TABLE = os.environ.get("BQ_TABLE", "metadata")
MOCK_GCP = os.environ.get("MOCK_GCP", "false").lower() == "true"

# Clients are initialized lazily so local mocking works cleanly
storage_client = None
bigquery_client = None

def get_storage_client():
    global storage_client
    if MOCK_GCP:
        return None
    if storage_client is None:
        from google.cloud import storage
        storage_client = storage.Client(project=PROJECT_ID)
    return storage_client

def get_bigquery_client():
    global bigquery_client
    if MOCK_GCP:
        return None
    if bigquery_client is None:
        from google.cloud import bigquery
        bigquery_client = bigquery.Client(project=PROJECT_ID)
    return bigquery_client

def extract_tags_from_text(text: str, max_tags: int = 5) -> list:
    """Extracts top frequent purely alphabetic words of length >= 5 as tags."""
    # Find all alphabetic words of length 5 or more
    words = re.findall(r"\b[a-zA-Z]{5,}\b", text)
    if not words:
        return ["text", "document"]
    
    # Lowercase and count frequencies
    words_lowercase = [w.lower() for w in words]
    counter = collections.Counter(words_lowercase)
    
    # Return the most common tags
    return [word for word, _ in counter.most_common(max_tags)]

def perform_ocr(bucket_name: str, object_name: str) -> dict:
    """Simulates OCR by fetching file and performing text parsing (if .txt) or mocking (otherwise)."""
    logger.info(f"Starting simulated OCR processing for gs://{bucket_name}/{object_name}")
    
    # Check if the file is a text file
    is_txt = object_name.lower().endswith(".txt")
    
    # Download content
    if MOCK_GCP:
        logger.info("[MOCK] Simulating download from Google Cloud Storage")
        if is_txt:
            # Provide sample text content for local testing
            content_bytes = (
                b"Google Cloud Platform serverless computing allows developers to build "
                b"and run applications and services without thinking about servers. "
                b"Serverless event-driven document pipelines are highly scalable and cost-effective. "
                b"Cloud Run, Pub/Sub, Cloud Storage, and BigQuery form a powerful combination."
            )
        else:
            content_bytes = b"%PDF-1.4 mock binary data"
    else:
        try:
            client = get_storage_client()
            bucket = client.bucket(bucket_name)
            blob = bucket.blob(object_name)
            if not blob.exists():
                raise FileNotFoundError(f"Blob gs://{bucket_name}/{object_name} does not exist.")
            content_bytes = blob.download_as_bytes()
            logger.info(f"Successfully downloaded {len(content_bytes)} bytes from GCS")
        except Exception as e:
            logger.error(f"Failed to download file from GCS: {e}")
            raise

    # Simulated OCR / Processing
    if is_txt:
        try:
            text_content = content_bytes.decode("utf-8", errors="ignore")
            word_count = len(text_content.split())
            tags = extract_tags_from_text(text_content)
            logger.info(f"Processed .txt file: word_count={word_count}, tags={tags}")
        except Exception as e:
            logger.error(f"Error parsing .txt content: {e}")
            word_count = 0
            tags = ["error-parsing"]
    else:
        # Mock OCR output for non-txt files (e.g. PDFs, images)
        import random
        word_count = random.randint(120, 850)
        file_ext = object_name.split(".")[-1].lower() if "." in object_name else "unknown"
        tags = ["mocked-ocr", "document", file_ext]
        logger.info(f"Mocked OCR for non-text file: word_count={word_count}, tags={tags}")
        
    return {
        "filename": object_name,
        "date": datetime.datetime.utcnow().isoformat() + "Z", # fallback event date
        "tags": tags,
        "word_count": word_count,
        "processed_at": datetime.datetime.utcnow().isoformat() + "Z"
    }

def stream_to_bigquery(metadata: dict):
    """Streams metadata row into the BigQuery table using table.insert_rows()."""
    if MOCK_GCP:
        logger.info(f"[MOCK] Streaming to BigQuery Table {BQ_DATASET}.{BQ_TABLE}: {metadata}")
        return True
        
    client = get_bigquery_client()
    table_ref = client.dataset(BQ_DATASET).table(BQ_TABLE)
    
    # Retrieve the table object to perform inserting
    try:
        table = client.get_table(table_ref)
    except Exception as e:
        logger.error(f"BigQuery Table {BQ_DATASET}.{BQ_TABLE} not found: {e}")
        raise
        
    # Stream insert
    # insert_rows expects a list of dictionaries
    # Note: BigQuery's client library inserts using JSON serialization, so date strings in ISO format work great.
    errors = client.insert_rows(table, [metadata])
    if errors:
        logger.error(f"Errors occurred during BigQuery streaming insert: {errors}")
        raise RuntimeError(f"BigQuery insert failed: {errors}")
        
    logger.info("Successfully streamed metadata row to BigQuery")
    return True

@app.route("/", methods=["POST"])
def process_trigger():
    """Receives and processes Pub/Sub Push messages."""
    envelope = request.get_json(silent=True)
    if not envelope:
        logger.error("Request body is empty or not JSON")
        return "Bad Request: Empty or invalid JSON", 400

    if not isinstance(envelope, dict) or "message" not in envelope:
        logger.error("Invalid Pub/Sub message format (missing 'message' field)")
        return "Bad Request: Missing Pub/Sub envelope 'message'", 400

    message = envelope["message"]
    
    # 1. Parse attributes or base64 data to get GCS bucket and object
    attributes = message.get("attributes", {})
    bucket_name = attributes.get("bucketId")
    object_name = attributes.get("objectId")
    event_type = attributes.get("eventType")
    
    # Log Pub/Sub message details
    logger.info(f"Received Pub/Sub message ID: {message.get('messageId')}")
    logger.debug(f"Attributes: {attributes}")

    # Fallback to decode base64 data payload if attributes are missing
    if not bucket_name or not object_name:
        data_b64 = message.get("data")
        if data_b64:
            try:
                data_str = base64.b64decode(data_b64).decode("utf-8")
                data_json = json.loads(data_str)
                bucket_name = data_json.get("bucket")
                object_name = data_json.get("name")
                logger.info(f"Extracted bucket='{bucket_name}', object='{object_name}' from message data payload")
            except Exception as e:
                logger.error(f"Failed to decode message data: {e}")
                
    if not bucket_name or not object_name:
        logger.error("Could not determine GCS bucket name or object name from notification.")
        # Return 200/204 to acknowledge the message so Pub/Sub doesn't retry a malformed request
        return "Ignored: Missing bucketId or objectId", 200

    # 2. Check Event Type (GCS Pub/Sub notifies on delete/archive too, we only want OBJECT_FINALIZE)
    # Note: local test triggers might not specify eventType, so we check if present
    if event_type and event_type != "OBJECT_FINALIZE":
        logger.info(f"Skipping event type: {event_type} (only processing OBJECT_FINALIZE)")
        return f"Ignored: event type {event_type}", 200

    # 3. Fetch creation/event time if available
    event_time = attributes.get("eventTime")

    # 4. Perform Simulated OCR
    try:
        metadata = perform_ocr(bucket_name, object_name)
        if event_time:
            metadata["date"] = event_time
    except FileNotFoundError as e:
        logger.warning(f"File not found during OCR (might have been deleted): {e}")
        return "Ignored: File not found", 200
    except Exception as e:
        logger.exception(f"Error processing OCR for gs://{bucket_name}/{object_name}: {e}")
        # Return 500 so Pub/Sub retries transient processing errors
        return "Internal Processing Error", 500

    # 5. Stream to BigQuery
    try:
        stream_to_bigquery(metadata)
    except Exception as e:
        logger.exception(f"Error streaming metadata to BigQuery: {e}")
        # Return 500 so Pub/Sub retries BQ write failures
        return "Internal Storage Error", 500

    return "Success", 200

@app.route("/health", methods=["GET"])
def health_check():
    """Simple status check endpoint."""
    return jsonify({
        "status": "healthy",
        "mock_mode": MOCK_GCP,
        "bq_dataset": BQ_DATASET,
        "bq_table": BQ_TABLE
    }), 200

if __name__ == "__main__":
    # Standard development server. Note: Gunicorn is used in production.
    port = int(os.environ.get("PORT", 8080))
    logger.info(f"Starting local Flask server on port {port}")
    app.run(host="0.0.0.0", port=port, debug=True)
