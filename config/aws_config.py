import os
from dotenv import load_dotenv
import boto3

# Load environment variables
load_dotenv()

AWS_REGION = os.getenv("AWS_REGION", "ap-southeast-1")
DYNAMODB_TABLE = os.getenv("DYNAMODB_TABLE", "HealthcareApp")
S3_BUCKET = os.getenv("S3_BUCKET", "healthcare-buckets")

# Boto3 clients
dynamodb = boto3.resource("dynamodb", region_name=AWS_REGION)
s3 = boto3.client("s3", region_name=AWS_REGION)
bedrock = boto3.client("bedrock-runtime", region_name=AWS_REGION)
