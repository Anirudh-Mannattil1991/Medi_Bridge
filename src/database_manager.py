# src/database_manager.py
import os
import boto3
from boto3.dynamodb.conditions import Key
from dotenv import load_dotenv
from typing import Any, Optional

# -----------------------------
# Load environment variables
# -----------------------------
load_dotenv()

AWS_ACCESS_KEY_ID = os.getenv("AWS_ACCESS_KEY_ID")
AWS_SECRET_ACCESS_KEY = os.getenv("AWS_SECRET_ACCESS_KEY")
AWS_REGION = os.getenv("AWS_DEFAULT_REGION")

DYNAMODB_TABLE_PATIENTS = os.getenv("DYNAMODB_TABLE_PATIENTS")
DYNAMODB_TABLE_DOCTORS = os.getenv("DYNAMODB_TABLE_DOCTORS")
DYNAMODB_TABLE_CLINICS = os.getenv("DYNAMODB_TABLE_CLINICS")
DYNAMODB_TABLE_VISITS = os.getenv("DYNAMODB_TABLE_VISITS")

# Check for missing table names
for var_name, value in [
    ("DYNAMODB_TABLE_PATIENTS", DYNAMODB_TABLE_PATIENTS),
    ("DYNAMODB_TABLE_DOCTORS", DYNAMODB_TABLE_DOCTORS),
    ("DYNAMODB_TABLE_CLINICS", DYNAMODB_TABLE_CLINICS),
    ("DYNAMODB_TABLE_VISITS", DYNAMODB_TABLE_VISITS),
]:
    if not value:
        raise ValueError(f"Environment variable {var_name} is not set or is empty. Check your .env file.")

# -----------------------------
# Initialize DynamoDB Resource
# -----------------------------
dynamodb: Any = boto3.resource(
    "dynamodb",
    aws_access_key_id=AWS_ACCESS_KEY_ID,
    aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
    region_name=AWS_REGION,
)

patients_table = dynamodb.Table(DYNAMODB_TABLE_PATIENTS)
doctors_table = dynamodb.Table(DYNAMODB_TABLE_DOCTORS)
clinics_table = dynamodb.Table(DYNAMODB_TABLE_CLINICS)
visits_table = dynamodb.Table(DYNAMODB_TABLE_VISITS)

# -----------------------------
# DatabaseManager Class
# -----------------------------
class DatabaseManager:
    @staticmethod
    def set_alerts(patient_id: str, clinic_id: str, alerts: list):
        patient = DatabaseManager.get_patient_by_id(patient_id, clinic_id)
        if not patient:
            return False
        patient["alerts"] = alerts
        try:
            patients_table.put_item(Item=patient)
            return True
        except Exception as e:
            print(f"❌ Failed to set alerts: {e}")
            return False

    @staticmethod
    def get_alerts(patient_id: str, clinic_id: str) -> list:
        patient = DatabaseManager.get_patient_by_id(patient_id, clinic_id)
        if not patient:
            return []
        return patient.get("alerts", [])

    @staticmethod
    def set_demographics(patient_id: str, clinic_id: str, address: str, phone: str, insurance: str):
        patient = DatabaseManager.get_patient_by_id(patient_id, clinic_id)
        if not patient:
            return False
        patient["address"] = address
        patient["phone"] = phone
        patient["insurance"] = insurance
        try:
            patients_table.put_item(Item=patient)
            return True
        except Exception as e:
            print(f"❌ Failed to set demographics: {e}")
            return False

    @staticmethod
    def get_demographics(patient_id: str, clinic_id: str) -> dict:
        patient = DatabaseManager.get_patient_by_id(patient_id, clinic_id)
        if not patient:
            return {"address": "", "phone": "", "insurance": ""}
        return {
            "address": patient.get("address", ""),
            "phone": patient.get("phone", ""),
            "insurance": patient.get("insurance", "")
        }

    @staticmethod
    def set_tasks(patient_id: str, clinic_id: str, tasks: list):
        patient = DatabaseManager.get_patient_by_id(patient_id, clinic_id)
        if not patient:
            return False
        patient["tasks"] = tasks
        try:
            patients_table.put_item(Item=patient)
            return True
        except Exception as e:
            print(f"❌ Failed to set tasks: {e}")
            return False

    @staticmethod
    def get_tasks(patient_id: str, clinic_id: str) -> list:
        patient = DatabaseManager.get_patient_by_id(patient_id, clinic_id)
        if not patient:
            return []
        return patient.get("tasks", [])

    @staticmethod
    def set_photo_url(patient_id: str, clinic_id: str, url: str):
        patient = DatabaseManager.get_patient_by_id(patient_id, clinic_id)
        if not patient:
            return False
        patient["photo_url"] = url
        try:
            patients_table.put_item(Item=patient)
            return True
        except Exception as e:
            print(f"❌ Failed to set photo url: {e}")
            return False

    @staticmethod
    def get_photo_url(patient_id: str, clinic_id: str) -> str:
        patient = DatabaseManager.get_patient_by_id(patient_id, clinic_id)
        if not patient:
            return ""
        return patient.get("photo_url", "")

    @staticmethod
    def set_discharge_summary(patient_id: str, clinic_id: str, summary: str):
        patient = DatabaseManager.get_patient_by_id(patient_id, clinic_id)
        if not patient:
            return False
        patient["discharge_summary"] = summary
        try:
            patients_table.put_item(Item=patient)
            return True
        except Exception as e:
            print(f"❌ Failed to set discharge summary: {e}")
            return False

    @staticmethod
    def get_discharge_summary(patient_id: str, clinic_id: str) -> str:
        patient = DatabaseManager.get_patient_by_id(patient_id, clinic_id)
        if not patient:
            return ""
        return patient.get("discharge_summary", "")

    @staticmethod
    def add_message(patient_id: str, clinic_id: str, sender: str, text: str):
        patient = DatabaseManager.get_patient_by_id(patient_id, clinic_id)
        if not patient:
            return False
        messages = patient.get("messages", [])
        messages.append({"from": sender, "text": text})
        patient["messages"] = messages
        try:
            patients_table.put_item(Item=patient)
            return True
        except Exception as e:
            print(f"❌ Failed to add message: {e}")
            return False

    @staticmethod
    def get_messages(patient_id: str, clinic_id: str) -> list:
        patient = DatabaseManager.get_patient_by_id(patient_id, clinic_id)
        if not patient:
            return []
        return patient.get("messages", [])

    @staticmethod
    def add_audit_log(patient_id: str, clinic_id: str, entry: str):
        patient = DatabaseManager.get_patient_by_id(patient_id, clinic_id)
        if not patient:
            return False
        log = patient.get("audit_log", [])
        log.append(entry)
        patient["audit_log"] = log
        try:
            patients_table.put_item(Item=patient)
            return True
        except Exception as e:
            print(f"❌ Failed to add audit log: {e}")
            return False

    @staticmethod
    def get_audit_log(patient_id: str, clinic_id: str) -> list:
        patient = DatabaseManager.get_patient_by_id(patient_id, clinic_id)
        if not patient:
            return []
        return patient.get("audit_log", [])
    @staticmethod
    def set_visit_reason(patient_id: str, clinic_id: str, reason: str):
        patient = DatabaseManager.get_patient_by_id(patient_id, clinic_id)
        if not patient:
            return False
        patient["visit_reason"] = reason
        try:
            patients_table.put_item(Item=patient)
            return True
        except Exception as e:
            print(f"❌ Failed to set visit reason: {e}")
            return False

    @staticmethod
    def get_visit_reason(patient_id: str, clinic_id: str) -> str:
        patient = DatabaseManager.get_patient_by_id(patient_id, clinic_id)
        if not patient:
            return ""
        return patient.get("visit_reason", "")

    @staticmethod
    def set_lab_results(patient_id: str, clinic_id: str, labs: list):
        patient = DatabaseManager.get_patient_by_id(patient_id, clinic_id)
        if not patient:
            return False
        patient["lab_results"] = labs
        try:
            patients_table.put_item(Item=patient)
            return True
        except Exception as e:
            print(f"❌ Failed to set lab results: {e}")
            return False

    @staticmethod
    def get_lab_results(patient_id: str, clinic_id: str) -> list:
        patient = DatabaseManager.get_patient_by_id(patient_id, clinic_id)
        if not patient:
            return []
        return patient.get("lab_results", [])

    @staticmethod
    def set_primary_doctor(patient_id: str, clinic_id: str, doctor: str):
        patient = DatabaseManager.get_patient_by_id(patient_id, clinic_id)
        if not patient:
            return False
        patient["primary_doctor"] = doctor
        try:
            patients_table.put_item(Item=patient)
            return True
        except Exception as e:
            print(f"❌ Failed to set primary doctor: {e}")
            return False

    @staticmethod
    def get_primary_doctor(patient_id: str, clinic_id: str) -> str:
        patient = DatabaseManager.get_patient_by_id(patient_id, clinic_id)
        if not patient:
            return ""
        return patient.get("primary_doctor", "")
    @staticmethod
    def set_patient_notes(patient_id: str, clinic_id: str, notes: str):
        patient = DatabaseManager.get_patient_by_id(patient_id, clinic_id)
        if not patient:
            return False
        # Update the 'notes' field to match demo data format
        patient["notes"] = notes
        try:
            patients_table.put_item(Item=patient)
            return True
        except Exception as e:
            print(f"❌ Failed to set notes: {e}")
            return False

    @staticmethod
    def get_patient_notes(patient_id: str, clinic_id: str) -> str:
        patient = DatabaseManager.get_patient_by_id(patient_id, clinic_id)
        if not patient:
            return ""
        # Check both 'notes' and 'patient_notes' fields for compatibility
        return patient.get("notes", patient.get("patient_notes", ""))
    @staticmethod
    def set_recent_vitals(patient_id: str, clinic_id: str, vitals: dict):
        patient = DatabaseManager.get_patient_by_id(patient_id, clinic_id)
        if not patient:
            return False
        patient["recent_vitals"] = vitals
        try:
            patients_table.put_item(Item=patient)
            return True
        except Exception as e:
            print(f"❌ Failed to set vitals: {e}")
            return False

    @staticmethod
    def get_recent_vitals(patient_id: str, clinic_id: str) -> dict:
        patient = DatabaseManager.get_patient_by_id(patient_id, clinic_id)
        if not patient:
            return {}
        return patient.get("recent_vitals", {})
    @staticmethod
    def set_urgent_flag(patient_id: str, clinic_id: str, is_urgent: bool):
        patient = DatabaseManager.get_patient_by_id(patient_id, clinic_id)
        if not patient:
            return False
        patient["is_urgent"] = is_urgent
        try:
            patients_table.put_item(Item=patient)
            return True
        except Exception as e:
            print(f"❌ Failed to set urgent flag: {e}")
            return False

    @staticmethod
    def get_urgent_flag(patient_id: str, clinic_id: str) -> bool:
        patient = DatabaseManager.get_patient_by_id(patient_id, clinic_id)
        if not patient:
            return False
        return patient.get("is_urgent", False)
    @staticmethod
    def get_next_appointment(patient_id: str, clinic_id: Optional[str] = None):
        patient = DatabaseManager.get_patient_by_id(patient_id, clinic_id)
        if not patient:
            return ""
        return patient.get("next_appointment", "")

    @staticmethod
    def set_next_appointment(patient_id: str, clinic_id: Optional[str], date_str: str):
        patient = DatabaseManager.get_patient_by_id(patient_id, clinic_id)
        if not patient:
            return False
        patient["next_appointment"] = date_str
        try:
            patients_table.put_item(Item=patient)
            return True
        except Exception as e:
            print(f"❌ Failed to set next appointment: {e}")
            return False
    @staticmethod
    def add_document_to_patient(patient_id: str, clinic_id: str, file_name: str, s3_key: str):
        patient = DatabaseManager.get_patient_by_id(patient_id, clinic_id)
        if not patient:
            return False
        doc_entry = {"file_name": file_name, "s3_key": s3_key}
        docs = patient.get("documents", [])
        docs.append(doc_entry)
        patient["documents"] = docs
        try:
            patients_table.put_item(Item=patient)
            return True
        except Exception as e:
            print(f"❌ Failed to add document: {e}")
            return False
    @staticmethod
    def get_medications_by_patient(patient_id: str, clinic_id: Optional[str] = None):
        """Return all medications for a patient (from patient record)."""
        patient = DatabaseManager.get_patient_by_id(patient_id, clinic_id)
        if not patient:
            return []
        return patient.get("medications", [])
    @staticmethod
    def get_all_clinics():
        """Return a list of all clinics"""
        try:
            response = clinics_table.scan()
            return response.get("Items", [])
        except Exception as e:
            print(f"❌ Failed to get clinics: {e}")
            return []

    @staticmethod
    def get_doctors_by_clinic(clinic_id: str):
        """Return a list of doctors in a specific clinic"""
        try:
            response = doctors_table.query(
                IndexName="clinic_id-index",
                KeyConditionExpression=Key("clinic_id").eq(clinic_id)
            )
            return response.get("Items", [])
        except Exception as e:
            print(f"❌ Failed to get doctors for clinic {clinic_id}: {e}")
            return []

    @staticmethod
    def get_patients_by_clinic(clinic_id: str):
        """Return all patients registered under a specific clinic"""
        try:
            response = patients_table.query(
                IndexName="clinic_id-index",
                KeyConditionExpression=Key("clinic_id").eq(clinic_id)
            )
            return response.get("Items", [])
        except Exception as e:
            print(f"❌ Failed to get patients for clinic {clinic_id}: {e}")
            return []

    @staticmethod
    def get_patient_by_id(patient_id: str, clinic_id: Optional[str] = None):
        """Retrieve a single patient by ID; optional clinic_id if composite key"""
        try:
            key = {"patient_id": patient_id}
            if clinic_id:
                key["clinic_id"] = clinic_id
            response = patients_table.get_item(Key=key)
            return response.get("Item", None)
        except Exception as e:
            print(f"❌ Failed to get patient {patient_id}: {e}")
            return None

    @staticmethod
    def get_visits_by_patient(patient_id: str, clinic_id: Optional[str] = None):
        """Return all visits of a patient using the patient_id-index GSI"""
        try:
            response = visits_table.query(
                IndexName="patient_id-index",
                KeyConditionExpression=Key("patient_id").eq(patient_id)
            )
            return response.get("Items", [])
        except Exception as e:
            print(f"❌ Failed to get visits for patient {patient_id}: {e}")
            return []

    @staticmethod
    def add_patient(patient_item: dict):
        """Add or update a patient"""
        try:
            required_fields = [
                "patient_id", "first_name", "last_name", "date_of_birth",
                "gender", "nationality", "clinic_id", "allergies",
                "chronic_conditions", "visits", "documents"
            ]
            for field in required_fields:
                if field not in patient_item:
                    patient_item[field] = [] if field in ["allergies", "chronic_conditions", "visits", "documents"] else ""
            patients_table.put_item(Item=patient_item)
            print(f"✅ Patient {patient_item.get('patient_id')} added/updated successfully")
        except Exception as e:
            print(f"❌ Failed to add patient {patient_item.get('patient_id')}: {e}")

    @staticmethod
    def add_visit(visit_item: dict):
        """Add a visit record"""
        try:
            required_fields = ["visit_id", "patient_id", "clinic_id", "date", "notes", "doctor_id"]
            for field in required_fields:
                if field not in visit_item:
                    visit_item[field] = ""
            visits_table.put_item(Item=visit_item)
            print(f"✅ Visit for patient {visit_item.get('patient_id')} added successfully")
        except Exception as e:
            print(f"❌ Failed to add visit for patient {visit_item.get('patient_id')}: {e}")

    @staticmethod
    def add_patient_document(clinic_id: str, patient_id: str, s3_key: str, file_name: str):
        """Attach an uploaded S3 file to a patient record"""
        patient = DatabaseManager.get_patient_by_id(patient_id, clinic_id)
        if not patient:
            print(f"❌ Patient {patient_id} not found in clinic {clinic_id}")
            return False
        documents = patient.get("documents", [])
        documents.append({"file_name": file_name, "s3_key": s3_key})
        patient["documents"] = documents
        try:
            patients_table.put_item(Item=patient)
            print(f"✅ Document {file_name} added to patient {patient_id}")
            return True
        except Exception as e:
            print(f"❌ Failed to add document to patient {patient_id}: {e}")
            return False