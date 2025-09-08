
import boto3
import os
import json
from datetime import datetime, timedelta
from botocore.exceptions import ClientError
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    import boto3.resources.base

# --- AWS Config ---
REGION = "us-east-1"
CLINICS_TABLE = "healthcare-clinics"
PATIENTS_TABLE = "healthcare-patients"
DOCTORS_TABLE = "healthcare-doctors"
VISITS_TABLE = "healthcare-visits"
S3_BUCKET = "healthcare-buckets-12345"


# --- AWS Clients ---
dynamodb: 'boto3.resources.base.ServiceResource' = boto3.resource("dynamodb", region_name=REGION)
s3 = boto3.client("s3", region_name=REGION)

# --- Dummy PDF/Text File Creation ---
def create_dummy_files():
    os.makedirs("demo_docs", exist_ok=True)
    pdf_path = "demo_docs/sample_report.pdf"
    txt_path = "demo_docs/lab_result.txt"
    # Create dummy PDF
    with open(pdf_path, "wb") as f:
        f.write(b"%PDF-1.4\n%Dummy PDF for demo\n%%EOF")
    # Create dummy text file
    with open(txt_path, "w") as f:
        f.write("Lab Result: HbA1c = 6.2%\nDate: 2024-06-01\n")

    # Create more detailed patient visit/consultation summaries for each patient
    patient_docs = [
        ("clinic-001/patient-001/visit_summary.txt", "Visit Summary for John Doe\nDate: 2024-06-01\nChief Complaint: Headache\nConsultation: Patient reports mild headache for 2 days. No fever. BP stable.\nAssessment: Tension headache.\nPlan: Advise rest, hydration, paracetamol as needed. Follow up in 2 weeks."),
        ("clinic-002/patient-002/consultation_notes.txt", "Consultation Notes for Jane Smith\nDate: 2024-06-02\nChief Complaint: Asthma review\nConsultation: Patient doing well, no recent attacks. Inhaler technique reviewed.\nAssessment: Asthma stable.\nPlan: Continue current meds, review in 1 month."),
        ("clinic-003/patient-003/visit_summary.txt", "Visit Summary for Alice Ng\nDate: 2024-06-03\nChief Complaint: Diabetes follow-up\nConsultation: Blood sugar logs reviewed. HbA1c improved. No complications.\nAssessment: Diabetes well controlled.\nPlan: Continue metformin, monitor diet, next review in 3 months."),
        ("clinic-004/patient-004/consultation_notes.txt", "Consultation Notes for Mohammed Ali\nDate: 2024-06-04\nChief Complaint: Cardiac review\nConsultation: No chest pain. Stress test scheduled.\nAssessment: Stable angina.\nPlan: Continue meds, urgent review if symptoms worsen.")
    ]
    for path, content in patient_docs:
        full_path = os.path.join("demo_docs", os.path.basename(path))
        with open(full_path, "w") as f:
            f.write(content)
    return pdf_path, txt_path, patient_docs

def upload_file_to_s3(local_path, s3_key):
    s3.upload_file(local_path, S3_BUCKET, s3_key)
    print(f"Uploaded {local_path} to s3://{S3_BUCKET}/{s3_key}")

def add_demo_data():
    # --- Clinics ---
    clinics = [
        {"clinic_id": "clinic-001", "clinic_name": "Sunrise Family Clinic"},
        {"clinic_id": "clinic-002", "clinic_name": "Downtown Medical Center"},
        {"clinic_id": "clinic-003", "clinic_name": "Green Valley Health"},
        {"clinic_id": "clinic-004", "clinic_name": "Harborview Clinic"}
    ]
    clinics_table = dynamodb.Table(CLINICS_TABLE)  # type: ignore[attr-defined]
    for clinic in clinics:
        clinics_table.put_item(Item=clinic)
        print(f"Added clinic: {clinic['clinic_name']}")

    # --- Doctors ---
    doctors = [
        {"doctor_id": "doc-001", "clinic_id": "clinic-001", "name": "Dr. Smith", "specialty": "Family Medicine"},
        {"doctor_id": "doc-002", "clinic_id": "clinic-002", "name": "Dr. Lee", "specialty": "Cardiology"},
        {"doctor_id": "doc-003", "clinic_id": "clinic-003", "name": "Dr. Patel", "specialty": "Internal Medicine"},
        {"doctor_id": "doc-004", "clinic_id": "clinic-004", "name": "Dr. Tan", "specialty": "Pediatrics"}
    ]
    doctors_table = dynamodb.Table(DOCTORS_TABLE)  # type: ignore[attr-defined]
    for doc in doctors:
        doctors_table.put_item(Item=doc)
        print(f"Added doctor: {doc['name']}")

    # --- Patients (with all features) ---
    now_str = datetime.now().isoformat()
    patients = [
        {
            "patient_id": "patient-001",
            "clinic_id": "clinic-001",
            "first_name": "John",
            "last_name": "Doe",
            "age": 42,
            "gender": "Male",
            "allergies": ["Penicillin"],
            "chronic_conditions": ["Hypertension"],
            "medications": ["Amlodipine"],
            "notes": "Follow up in 2 weeks.",
            "recent_vitals": {"BP": "120/80", "HR": "72", "Temp": "36.8"},
            "visit_reason": "Routine checkup",
            "lab_results": [
                        {"test": "Hb", "value": "13.5", "unit": "g/dL"},
                        {"test": "WBC", "value": "6.2", "unit": "10^9/L"}
                    ],
                    "primary_doctor": "Dr. Smith",
                    "urgent": False,
                    "documents": [
                        "clinic-001/patient-001/sample_report.pdf",
                        "clinic-001/patient-001/lab_result.txt",
                        "clinic-001/patient-001/visit_summary.txt"
                    ],
                    "tasks": [
                        {"task": "Order ECG", "done": False},
                        {"task": "Review labs", "done": True}
                    ],
                    "audit_log": [
                        {"action": "Vitals updated", "by": "Dr. Smith", "timestamp": now_str},
                        {"action": "Lab result uploaded", "by": "Nurse", "timestamp": now_str}
                    ],
                    "address": "123 Main St",
                    "phone": "555-1234",
                    "insurance": "MediCare",
                    "photo_url": "",
                    "discharge_summary": "Patient stable, follow up in 2 weeks.",
                    "messages": [
                        {"from": "Dr. Smith", "to": "Nurse", "content": "Please prep patient for ECG."},
                        {"from": "Nurse", "to": "Dr. Smith", "content": "ECG completed and results available."}
                    ],
                    "alerts": ["Family history of heart disease"],
                    "next_appointment": "2024-12-20",
                    "demographics": {"address": "123 Main St", "phone": "555-1234", "insurance": "MediCare"}
                },
                {
                    "patient_id": "patient-002",
                    "clinic_id": "clinic-002",
                    "first_name": "Jane",
                    "last_name": "Smith",
                    "age": 28,
                    "gender": "Female",
                    "allergies": [],
                    "chronic_conditions": ["Asthma"],
                    "medications": ["Salbutamol"],
                    "notes": "Needs inhaler refill.",
                    "recent_vitals": {"BP": "110/70", "HR": "80", "Temp": "37.0"},
                    "visit_reason": "Asthma review",
                    "lab_results": [
                        {"test": "Peak Flow", "value": "400", "unit": "L/min"}
                    ],
                    "primary_doctor": "Dr. Lee",
                    "urgent": True,
                    "documents": [
                        "clinic-002/patient-002/sample_report.pdf",
                        "clinic-002/patient-002/consultation_notes.txt"
                    ],
                    "tasks": [
                        {"task": "Check inhaler technique", "done": False}
                    ],
                    "audit_log": [
                        {"action": "Urgent flag set", "by": "Dr. Lee", "timestamp": now_str}
                    ],
                    "address": "456 Oak Ave",
                    "phone": "555-5678",
                    "insurance": "HealthPlus",
                    "photo_url": "",
                    "discharge_summary": "Asthma stable, urgent review in 1 week.",
                    "messages": [
                        {"from": "Dr. Lee", "to": "Jane Smith", "content": "Remember to bring your inhaler next visit."},
                        {"from": "Jane Smith", "to": "Dr. Lee", "content": "Will do, thank you for the reminder."}
                    ],
                    "alerts": ["Severe asthma - avoid triggers"],
                    "next_appointment": "2024-12-18",
                    "demographics": {"address": "456 Oak Ave", "phone": "555-5678", "insurance": "HealthPlus"}
                },
                {
                    "patient_id": "patient-003",
                    "clinic_id": "clinic-003",
                    "first_name": "Alice",
                    "last_name": "Ng",
                    "age": 55,
                    "gender": "Female",
                    "allergies": ["Latex"],
                    "chronic_conditions": ["Diabetes"],
                    "medications": ["Metformin"],
                    "notes": "Monitor blood sugar closely.",
                    "recent_vitals": {"BP": "130/85", "HR": "78", "Temp": "36.5"},
                    "visit_reason": "Diabetes follow-up",
                    "lab_results": [
                        {"test": "HbA1c", "value": "7.2", "unit": "%"}
                    ],
                    "primary_doctor": "Dr. Patel",
                    "urgent": False,
                    "documents": [
                        "clinic-003/patient-003/sample_report.pdf",
                        "clinic-003/patient-003/visit_summary.txt"
                    ],
                    "tasks": [
                        {"task": "Schedule eye exam", "done": False}
                    ],
                    "audit_log": [
                        {"action": "Medication updated", "by": "Dr. Patel", "timestamp": now_str}
                    ],
                    "address": "789 Pine Rd",
                    "phone": "555-9012",
                    "insurance": "CareShield",
                    "photo_url": "",
                    "discharge_summary": "Diabetes controlled, next review in 3 months.",
                    "messages": [
                        {"from": "Dr. Patel", "to": "Alice Ng", "content": "Please bring your glucose log next time."},
                        {"from": "Nurse", "to": "Dr. Patel", "content": "Patient education materials provided."}
                    ],
                    "alerts": ["Monitor HbA1c levels closely"],
                    "next_appointment": "2024-12-25",
                    "demographics": {"address": "789 Pine Rd", "phone": "555-9012", "insurance": "CareShield"}
                },
                {
                    "patient_id": "patient-004",
                    "clinic_id": "clinic-004",
                    "first_name": "Mohammed",
                    "last_name": "Ali",
                    "age": 34,
                    "gender": "Male",
                    "allergies": ["Aspirin"],
                    "chronic_conditions": ["Coronary artery disease"],
                    "medications": ["Aspirin", "Atorvastatin"],
                    "notes": "Monitor for chest pain.",
                    "recent_vitals": {"BP": "140/90", "HR": "85", "Temp": "37.2"},
                    "visit_reason": "Cardiac review",
                    "lab_results": [
                        {"test": "Cholesterol", "value": "5.8", "unit": "mmol/L"}
                    ],
                    "primary_doctor": "Dr. Lee",
                    "urgent": True,
                    "documents": [
                        "clinic-004/patient-004/sample_report.pdf",
                        "clinic-004/patient-004/consultation_notes.txt"
                    ],
                    "tasks": [
                        {"task": "Arrange stress test", "done": False}
                    ],
                    "audit_log": [
                        {"action": "Urgent flag set", "by": "Dr. Lee", "timestamp": now_str}
                    ],
                    "address": "321 Maple Ave",
                    "phone": "555-3456",
                    "insurance": "PrimeCare",
                    "photo_url": "",
                    "discharge_summary": "Stable angina, urgent review in 2 weeks.",
                    "messages": [
                        {"from": "Dr. Lee", "to": "Mohammed Ali", "content": "Call clinic if chest pain worsens."},
                        {"from": "Mohammed Ali", "to": "Dr. Lee", "content": "Understood, will monitor symptoms closely."}
                    ],
                    "alerts": ["High cardiovascular risk", "Urgent follow-up required"],
                    "next_appointment": "2024-12-22",
                    "demographics": {"address": "321 Maple Ave", "phone": "555-3456", "insurance": "PrimeCare"}
                }
            ]

# --- Main ---
if __name__ == "__main__":
    print("Creating dummy files...")
    pdf_path, txt_path, patient_docs = create_dummy_files()
    print("Uploading files to S3...")
    # Upload for each patient/clinic
    upload_file_to_s3(pdf_path, "clinic-001/patient-001/sample_report.pdf")
    upload_file_to_s3(txt_path, "clinic-001/patient-001/lab_result.txt")
    upload_file_to_s3(pdf_path, "clinic-002/patient-002/sample_report.pdf")
    upload_file_to_s3(pdf_path, "clinic-003/patient-003/sample_report.pdf")
    upload_file_to_s3(pdf_path, "clinic-004/patient-004/sample_report.pdf")
    # Upload new patient visit/consultation docs
    for s3_key, _ in patient_docs:
        local_path = os.path.join("demo_docs", os.path.basename(s3_key))
        upload_file_to_s3(local_path, s3_key)
    print("Adding demo data to DynamoDB...")
    add_demo_data()
    print("✅ Demo data upload complete!")