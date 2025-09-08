# src/patient_models.py

from dataclasses import dataclass, field
from typing import List, Dict

@dataclass
class Visit:
    patient_id: str
    clinic_id: str
    date: str
    notes: str
    doctor_id: str = ""

@dataclass
class Patient:
    patient_id: str
    first_name: str
    last_name: str
    date_of_birth: str
    gender: str
    nationality: str
    clinic_id: str

    allergies: List[str] = field(default_factory=list)
    chronic_conditions: List[str] = field(default_factory=list)
    visits: List[Visit] = field(default_factory=list)
    documents: List[Dict[str, str]] = field(default_factory=list)
    medications: List[Dict[str, str]] = field(default_factory=list)  # e.g., [{"name": "Paracetamol", "dose": "500mg", "start": "2023-01-01", "end": "2023-01-05"}]
    next_appointment: str = ""  # ISO date string for next appointment
    is_urgent: bool = False  # Urgent case flag
    recent_vitals: dict = field(default_factory=dict)  # e.g., {"BP": "120/80", "HR": 72, "Temp": 36.8}
    patient_notes: str = ""  # Free-text notes/comments
    visit_reason: str = ""  # Reason for last visit
    lab_results: list = field(default_factory=list)  # e.g., [{"test": "Hb", "value": "13.2", "unit": "g/dL"}]
    primary_doctor: str = ""  # Doctor assigned
    alerts: list = field(default_factory=list)  # e.g., ["Penicillin allergy", "High K+"]
    address: str = ""
    phone: str = ""
    insurance: str = ""
    tasks: list = field(default_factory=list)  # e.g., ["Order ECG", "Call family"]
    photo_url: str = ""
    discharge_summary: str = ""
    messages: list = field(default_factory=list)  # e.g., [{"from": "Dr. Lee", "text": "Please review labs."}]
    audit_log: list = field(default_factory=list)  # e.g., ["Vitals updated by Dr. Lee"]

    def add_visit(self, visit: Visit):
        """Add a Visit object to the patient's visit list."""
        self.visits.append(visit)

    def add_document(self, file_name: str, s3_key: str):
        """Attach a document to the patient."""
        self.documents.append({"file_name": file_name, "s3_key": s3_key})

    def summary(self) -> str:
        """
        Generate a quick summary of the patient.
        """
        conditions = ", ".join(self.chronic_conditions) if self.chronic_conditions else "None"
        return (
            f"Patient {self.first_name} {self.last_name} "
            f"is a {self.gender} born on {self.date_of_birth} "
            f"with chronic conditions: {conditions}."
        )