# src/aws_services.py


import os
import boto3
from botocore.exceptions import ClientError
from dotenv import load_dotenv
import io
from typing import Optional

# -----------------------------
# Load environment variables
# -----------------------------
load_dotenv()

AWS_ACCESS_KEY_ID = os.getenv("AWS_ACCESS_KEY_ID")
AWS_SECRET_ACCESS_KEY = os.getenv("AWS_SECRET_ACCESS_KEY")
AWS_REGION = os.getenv("AWS_DEFAULT_REGION")
BUCKET_NAME = os.getenv("S3_BUCKET_DOCUMENTS")
BEDROCK_MODEL_ID = os.getenv("BEDROCK_MODEL_ID")

# -----------------------------
# Initialize AWS clients
# -----------------------------
s3_client = boto3.client(
    "s3",
    aws_access_key_id=AWS_ACCESS_KEY_ID,
    aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
    region_name=AWS_REGION
)

bedrock_client = boto3.client(
    "bedrock-runtime",
    region_name=AWS_REGION,
    aws_access_key_id=AWS_ACCESS_KEY_ID,
    aws_secret_access_key=AWS_SECRET_ACCESS_KEY
)

# -----------------------------
# S3 Functions
# -----------------------------
def upload_to_s3(file_or_bytes, s3_key: str) -> str:
    """Uploads a file (path or bytes) to S3 and returns the S3 key."""
    s3 = boto3.client('s3')
    if isinstance(file_or_bytes, str):
        s3.upload_file(file_or_bytes, BUCKET_NAME, s3_key)
    else:
        s3.upload_fileobj(io.BytesIO(file_or_bytes), BUCKET_NAME, s3_key)
    return s3_key

def generate_presigned_url(s3_key: str, bucket: Optional[str] = None, expiration: int = 3600) -> Optional[str]:
    bucket_name = bucket if bucket is not None else BUCKET_NAME
    if not bucket_name:
        print("❌ S3 bucket name is not set.")
        return None
    try:
        url = s3_client.generate_presigned_url(
            "get_object",
            Params={"Bucket": bucket_name, "Key": s3_key},
            ExpiresIn=expiration
        )
        return url
    except ClientError as e:
        print(f"❌ Failed to generate presigned URL: {e}")
        return None

def list_files_in_s3(prefix: str = "", bucket: Optional[str] = None) -> list:
    bucket_name = bucket if bucket is not None else BUCKET_NAME
    if not bucket_name:
        print("❌ S3 bucket name is not set.")
        return []
    try:
        response = s3_client.list_objects_v2(Bucket=bucket_name, Prefix=prefix)
        contents = response.get("Contents", [])
        return [obj["Key"] for obj in contents]
    except ClientError as e:
        print(f"❌ Failed to list files in S3: {e}")
        return []

# -----------------------------
# AWS AI / Bedrock Function
# -----------------------------
def generate_ai_summary(text: str, model_id: Optional[str] = None) -> str:
    """
    Call AWS Bedrock AI model (Anthropic Claude 3 Sonnet or similar) to generate a summary.
    Handles system/human message structure and proper content type.
    """
    model_id_final = model_id if model_id is not None else BEDROCK_MODEL_ID
    if not model_id_final:
        return "❌ Bedrock model ID is not set."
    if not text or not str(text).strip():
        return "No input text provided."

    import json
    system_prompt = (
        "You are a helpful medical assistant that provides clear, concise answers in plain text. "
        "Keep responses brief and conversational, like a friendly doctor explaining things to a patient. "
        "Avoid technical jargon and formatting symbols."
    )
    messages = [
        {"role": "user", "content": str(text)}
    ]
    try:
        body = json.dumps({
            "system": system_prompt,
            "messages": messages,
            "temperature": 0.2,
            "max_tokens": 500,
            "anthropic_version": "bedrock-2023-05-31"
        })
        response = bedrock_client.invoke_model(
            modelId=model_id_final,
            contentType="application/json",
            body=body
        )
        output = response["body"].read().decode("utf-8")
        
        # Parse the JSON response and extract just the text content
        try:
            response_data = json.loads(output)
            if isinstance(response_data, dict) and "content" in response_data:
                if isinstance(response_data["content"], list) and len(response_data["content"]) > 0:
                    text_content = response_data["content"][0].get("text", "")
                elif isinstance(response_data["content"], dict):
                    text_content = response_data["content"].get("text", "")
                else:
                    text_content = str(response_data["content"])
            else:
                text_content = output
        except json.JSONDecodeError:
            text_content = output
            
        if not text_content or text_content.strip().lower() == "none":
            return "[No response from model]"
        
        # Clean up the text - remove extra whitespace and formatting
        clean_text = text_content.strip()
        clean_text = ' '.join(clean_text.split())  # Normalize whitespace
        
        return clean_text
    except Exception as e:
        return f"❌ AWS Bedrock call failed: {e}"