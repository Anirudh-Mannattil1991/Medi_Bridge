# test_dynamodb.py

from pydantic import BaseModel
from src.database_manager import DatabaseManager

# -----------------------------
# Pydantic Models
# -----------------------------
class Clinic(BaseModel):
    clinic_id: str
    name: str
    address: str
    phone: str

class Doctor(BaseModel):
    doctor_id: str
    first_name: str
    last_name: str
    clinic_id: str
    specialty: str

class Patient(BaseModel):
    patient_id: str
    first_name: str
    last_name: str
    clinic_id: str
    date_of_birth: str
    gender: str
    nationality: str

# -----------------------------
# Test Function
# -----------------------------
def test_database():
    print("🔍 Starting DynamoDB test...")

    # Create test clinic
    clinic = Clinic(
        clinic_id="clinic-001",
        name="Test Clinic",
        address="123 Test Street",
        phone="12345678"
    )

    # Create test doctor
    doctor = Doctor(
        doctor_id="doctor-001",
        first_name="John",
        last_name="Doe",
        clinic_id=clinic.clinic_id,
        specialty="General Practice"
    )

    # Create test patient
    patient = Patient(
        patient_id="patient-001",
        first_name="Jane",
        last_name="Patient",
        clinic_id=clinic.clinic_id,
        date_of_birth="1990-01-01",
        gender="F",
        nationality="Singaporean"
    )

    db = DatabaseManager()


    # Add patient to DynamoDB
    print("\n👉 Adding patient to DynamoDB...")
    db.add_patient(patient.dict())

    # Add visit to DynamoDB
    print("\n👉 Adding visit to DynamoDB...")
    visit = {
        "visit_id": "mock_visit_123",
        "patient_id": patient.patient_id,
        "clinic_id": clinic.clinic_id,
        "date": "2025-09-04",
        "notes": "Mock visit for testing.",
        "doctor_id": "doc_001"
    }
    db.add_visit(visit)

    # Get patient by ID
    print("\n👉 Fetching patient by ID...")
    fetched_patient = db.get_patient_by_id(patient.patient_id, clinic.clinic_id)
    if fetched_patient:
        print("✅ Successfully fetched patient:")
        print(fetched_patient)
    else:
        print("❌ Failed to fetch patient")

    # Get all patients in clinic
    print("\n👉 Fetching all patients in clinic...")
    patients_in_clinic = db.get_patients_by_clinic(clinic.clinic_id)
    print(f"✅ Patients in {clinic.name}: {patients_in_clinic}")

if __name__ == "__main__":
    test_database()