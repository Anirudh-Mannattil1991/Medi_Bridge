from src.database_manager import DatabaseManager

def test_get_all_clinics():
    """Test retrieving all clinics."""
    print("=== Testing get_all_clinics ===")
    clinics = DatabaseManager.get_all_clinics()
    print("Clinics:", clinics)
    if not clinics:
        print("No clinics found. Using mock clinic_id: test_clinic_001")
        return "test_clinic_001"
    return clinics[0]['clinic_id']  # If clinics exist, return the first clinic_id

def test_get_doctors_by_clinic(clinic_id):
    """Test retrieving doctors by clinic."""
    print("\n=== Testing get_doctors_by_clinic ===")
    doctors = DatabaseManager.get_doctors_by_clinic(clinic_id)
    print(f"Doctors in clinic {clinic_id}:", doctors)
    return doctors

def test_get_patients_by_clinic(clinic_id):
    """Test retrieving patients by clinic."""
    print("\n=== Testing get_patients_by_clinic ===")
    patients = DatabaseManager.get_patients_by_clinic(clinic_id)
    print(f"Patients in clinic {clinic_id}:", patients)
    return patients

def test_get_patient_by_id(patient_id, clinic_id):
    """Test retrieving patient by ID."""
    print("\n=== Testing get_patient_by_id ===")
    patient = DatabaseManager.get_patient_by_id(patient_id, clinic_id)
    print(f"Patient with ID {patient_id}:", patient)
    return patient

def test_get_visits_by_patient(patient_id, clinic_id):
    """Test retrieving visits by patient ID."""
    print("\n=== Testing get_visits_by_patient ===")
    visits = DatabaseManager.get_visits_by_patient(patient_id, clinic_id)
    print(f"Visits for patient {patient_id}:", visits)
    return visits

def test_add_patient(clinic_id):
    """Test adding a patient."""
    print("\n=== Testing add_patient ===")
    patient_id = "mock_patient_123"
    DatabaseManager.add_patient({
        "patient_id": patient_id,
        "first_name": "John",
        "last_name": "Doe",
        "date_of_birth": "1989-01-01",
        "gender": "Male",
        "nationality": "Testland",
        "clinic_id": clinic_id,
        "allergies": [],
        "chronic_conditions": ["Diabetes", "Hypertension"],
        "visits": [],
        "documents": []
    })
    print(f"✅ Patient {patient_id} added/updated successfully")
    return patient_id

def test_add_visit(patient_id, clinic_id):
    """Test adding a visit record."""
    print("\n=== Testing add_visit ===")
    visit_item = {
        "visit_id": "mock_visit_123",
        "patient_id": patient_id,
        "clinic_id": clinic_id,
        "date": "2025-09-04",
        "notes": "Follow-up for blood pressure check",
        "doctor_id": "doc_001"
    }
    DatabaseManager.add_visit(visit_item)
    print(f"✅ Visit for patient {patient_id} added successfully")

def test_full_system():
    """Test full system integration (add patient, add visit, get data)."""
    print("\n=== FULL SYSTEM TEST ===")

    # Step 1: Test getting clinics and choosing one
    clinic_id = test_get_all_clinics()

    # Step 2: Test getting doctors and patients for the selected clinic
    test_get_doctors_by_clinic(clinic_id)
    test_get_patients_by_clinic(clinic_id)

    # Step 3: Test adding a patient
    patient_id = test_add_patient(clinic_id)

    # Step 4: Test adding a visit
    test_add_visit(patient_id, clinic_id)

    # Step 5: Test getting patient by ID
    test_get_patient_by_id(patient_id, clinic_id)

    # Step 6: Test getting visits for a patient
    test_get_visits_by_patient(patient_id, clinic_id)

if __name__ == "__main__":
    test_full_system()