import base64
import json
import os
import subprocess
import time
import urllib.request
import urllib.error
import sys

def run_local_tests():
    print("=== Starting Local Pipeline Testing ===")
    
    # Define port and start the Flask server in background with MOCK_GCP=true
    port = 8888
    env = os.environ.copy()
    env["MOCK_GCP"] = "true"
    env["PORT"] = str(port)
    
    # Path to main.py
    main_path = os.path.join(os.path.dirname(__file__), "..", "processor", "main.py")
    
    print(f"Starting Flask server on port {port} using mock GCP clients...")
    server_process = subprocess.Popen(
        [sys.executable, main_path],
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )
    
    # Wait a bit for server to start
    time.sleep(2)
    
    # Check if server is running
    if server_process.poll() is not None:
        stdout, stderr = server_process.communicate()
        print("Error: Flask server failed to start.")
        print(f"STDOUT: {stdout}")
        print(f"STDERR: {stderr}")
        sys.exit(1)
        
    try:
        # Test 1: Check health endpoint
        print("\nTest 1: Querying /health endpoint...")
        req = urllib.request.Request(f"http://localhost:{port}/health", method="GET")
        with urllib.request.urlopen(req) as response:
            status_code = response.getcode()
            body = response.read().decode("utf-8")
            data = json.loads(body)
            print(f"Health Response: Status {status_code}, Body: {data}")
            assert status_code == 200
            assert data["mock_mode"] is True
            print("OK - Health endpoint works!")

        # Test 2: Send simulated text file GCS upload event
        print("\nTest 2: Sending simulated GCS upload event for a .txt file...")
        # Payload representing GCS Pub/Sub Notification envelope
        txt_payload = {
            "message": {
                "attributes": {
                    "bucketId": "mock-bucket",
                    "objectId": "documents/sample_document.txt",
                    "eventType": "OBJECT_FINALIZE",
                    "eventTime": "2026-06-16T14:41:09.123456Z"
                },
                "messageId": "999999999"
            }
        }
        req_data = json.dumps(txt_payload).encode("utf-8")
        req = urllib.request.Request(
            f"http://localhost:{port}/",
            data=req_data,
            headers={"Content-Type": "application/json"},
            method="POST"
        )
        with urllib.request.urlopen(req) as response:
            status_code = response.getcode()
            body = response.read().decode("utf-8")
            print(f"Response: Status {status_code}, Body: {body}")
            assert status_code == 200
            print("OK - Text file upload simulation works!")

        # Test 3: Send simulated PDF file GCS upload event
        print("\nTest 3: Sending simulated GCS upload event for a .pdf file...")
        pdf_payload = {
            "message": {
                "attributes": {
                    "bucketId": "mock-bucket",
                    "objectId": "invoices/billing_invoice.pdf",
                    "eventType": "OBJECT_FINALIZE",
                    "eventTime": "2026-06-16T14:42:00.000Z"
                },
                "messageId": "1000000000"
            }
        }
        req_data = json.dumps(pdf_payload).encode("utf-8")
        req = urllib.request.Request(
            f"http://localhost:{port}/",
            data=req_data,
            headers={"Content-Type": "application/json"},
            method="POST"
        )
        with urllib.request.urlopen(req) as response:
            status_code = response.getcode()
            body = response.read().decode("utf-8")
            print(f"Response: Status {status_code}, Body: {body}")
            assert status_code == 200
            print("OK - PDF file upload simulation works!")

        # Test 4: Send non-finalize event (should be ignored with 200 status)
        print("\nTest 4: Sending simulated non-finalize event (OBJECT_DELETE)...")
        delete_payload = {
            "message": {
                "attributes": {
                    "bucketId": "mock-bucket",
                    "objectId": "documents/sample_document.txt",
                    "eventType": "OBJECT_DELETE"
                },
                "messageId": "1000000001"
            }
        }
        req_data = json.dumps(delete_payload).encode("utf-8")
        req = urllib.request.Request(
            f"http://localhost:{port}/",
            data=req_data,
            headers={"Content-Type": "application/json"},
            method="POST"
        )
        with urllib.request.urlopen(req) as response:
            status_code = response.getcode()
            body = response.read().decode("utf-8")
            print(f"Response: Status {status_code}, Body: {body}")
            assert status_code == 200
            assert "Ignored" in body
            print("OK - Ignore non-finalize event works!")

        print("\n=== All Local Tests Passed Successfully! ===")

    except AssertionError as e:
        print(f"\nERROR - Assertion Failed: {e}")
        sys.exit(1)
    except urllib.error.HTTPError as e:
        print(f"\nERROR - HTTP Error {e.code}: {e.read().decode('utf-8', errors='ignore')}")
        sys.exit(1)
    except Exception as e:
        print(f"\nERROR - Unexpected error during testing: {e}")
        sys.exit(1)
    finally:
        print("\nShutting down Flask server...")
        server_process.terminate()
        try:
            server_process.wait(timeout=5)
            print("Server process terminated cleanly.")
        except subprocess.TimeoutExpired:
            server_process.kill()
            print("Server process killed.")

if __name__ == "__main__":
    run_local_tests()
