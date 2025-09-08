
import os
from typing import Optional
from src.aws_services import upload_to_s3
from src.database_manager import DatabaseManager

# -----------------------------
# Configuration
# -----------------------------

CLINIC_ID: str = "clinic-001"
PATIENT_ID: str = "patient-test-123"
LOCAL_FILE_PATH: str = "test.txt"
S3_KEY: str = f"{CLINIC_ID}/{PATIENT_ID}/test.txt"
BUCKET_NAME: Optional[str] = os.getenv("S3_BUCKET_DOCUMENTS")  # make sure your .env has this

# -----------------------------
# Step 1: Verify patient exists
# -----------------------------

patient = DatabaseManager.get_patient_by_id(patient_id=PATIENT_ID, clinic_id=CLINIC_ID)

print("🔍 Patient record retrieved:", patient)  # DEBUG LINE


if not patient:
    print(f"❌ Patient {PATIENT_ID} not found in clinic {CLINIC_ID}")
    exit(1)

# -----------------------------
# Step 2: Upload document
# -----------------------------

if not BUCKET_NAME:
    print("❌ S3_BUCKET_DOCUMENTS environment variable is not set.")
    exit(1)

print(f"Uploading {LOCAL_FILE_PATH} to s3://{BUCKET_NAME}/{S3_KEY} ...")
try:
    upload_success = upload_to_s3(LOCAL_FILE_PATH, s3_key=S3_KEY)
    if upload_success:
        print("✅ Upload successful!")
    else:
        print("❌ Upload failed!")
except Exception as e:
    print(f"❌ Failed to upload: {e}")
