# test_db.py
from src.database_manager import DatabaseManager

print("=== DATABASE MANAGER TESTS ===\n")

# 1️⃣ Get all clinics
clinics = DatabaseManager.get_all_clinics()
print("Clinics:", clinics)

# Use a valid clinic_id for further tests
if clinics:
    clinic_id = clinics[0]["clinic_id"]
    print(f"Using clinic_id: {clinic_id}\n")
else:
    clinic_id = "test_clinic_001"  # Mock ID for testing
    print(f"No clinics found. Using mock clinic_id: {clinic_id}\n")

# 2️⃣ Get doctors by clinic
doctors = DatabaseManager.get_doctors_by_clinic(clinic_id)
print(f"Doctors in clinic {clinic_id}:", doctors, "\n")

# 3️⃣ Get patients by clinic
patients = DatabaseManager.get_patients_by_clinic(clinic_id)
print(f"Patients in clinic {clinic_id}:", patients, "\n")

# 4️⃣ Get single patient by ID
if patients:
    patient_id = patients[0]["patient_id"]
else:
    patient_id = "test_patient_001"  # Mock patient ID
print(f"Testing get_patient_by_id with patient_id: {patient_id}")
patient = DatabaseManager.get_patient_by_id(patient_id, clinic_id)
print("Patient:", patient, "\n")

# 5️⃣ Get visits for patient
visits = DatabaseManager.get_visits_by_patient(patient_id, clinic_id)
print(f"Visits for patient {patient_id}:", visits, "\n")

# 6️⃣ Add a new patient (mock)
new_patient = {
    "patient_id": "mock_patient_123",
    "first_name": "Test",
    "last_name": "Patient",
    "clinic_id": clinic_id,
    "date_of_birth": "2000-01-01",
    "gender": "F",
    "allergies": [],
    "chronic_conditions": []
}
DatabaseManager.add_patient(new_patient)


# 7️⃣ Add a visit (mock)
new_visit = {
    "visit_id": "mock_visit_123",
    "patient_id": "mock_patient_123",
    "clinic_id": clinic_id,
    "date": "2025-09-04",
    "notes": "Mock visit for testing.",
    "doctor_id": "doc_001"
}
DatabaseManager.add_visit(new_visit)

print("\n✅ DatabaseManager basic tests completed.")
