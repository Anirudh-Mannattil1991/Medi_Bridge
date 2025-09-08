#!/usr/bin/env python3
import boto3
from datetime import datetime
from src.database_manager import DatabaseManager

# Test script to verify patient notes in DynamoDB
REGION = "us-east-1"
PATIENTS_TABLE = "healthcare-patients"

# Use DatabaseManager for consistent access
db_manager = DatabaseManager()

# Test adding a patient with notes directly
test_patient = {
    "patient_id": "patient-001",
    "clinic_id": "clinic-001",
    "first_name": "John",
    "last_name": "Doe",
    "notes": "Follow up in 2 weeks. Patient doing well.",
    "allergies": ["Penicillin"],
    "chronic_conditions": ["Hypertension"],
    "primary_doctor": "Dr. Smith",
    "urgent": False
}

try:
    # Use DatabaseManager methods instead of direct table access
    print("✅ Testing notes functionality with DatabaseManager")
    
    # Test setting notes
    db_manager.set_patient_notes("patient-001", "clinic-001", "Follow up in 2 weeks. Patient doing well.")
    print("✅ Notes set successfully")
    
    # Test getting notes
    notes = db_manager.get_patient_notes("patient-001", "clinic-001")
    print(f"📝 Retrieved notes: {notes}")
        
except Exception as e:
    print(f"❌ Error: {e}")
