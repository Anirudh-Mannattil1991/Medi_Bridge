# test_s3.py
import os
from src.aws_services import upload_to_s3

# -----------------------------
# Test Parameters
# -----------------------------
BUCKET_NAME = "healthcare-buckets-12345"
TEST_FILE = "test.txt"
S3_KEY = "test_folder/test.txt"

# -----------------------------
# Create a dummy file
# -----------------------------
if not os.path.exists(TEST_FILE):
    with open(TEST_FILE, "w") as f:
        f.write("This is a test file for S3 upload.")
    print(f"Created dummy file: {TEST_FILE}")

# -----------------------------
# Upload to S3
# -----------------------------
upload_to_s3(TEST_FILE, S3_KEY)
