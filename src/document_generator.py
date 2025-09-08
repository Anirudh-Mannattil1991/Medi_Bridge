# src/document_generator.py

import os
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

# Ensure output directory exists
os.makedirs("output", exist_ok=True)


def create_medical_certificate(
    clinic_id: str,
    patient_id: str,
    patient_data: dict,
    days_unfit: int = 2,
    doctor_name: str = "",
    clinic_name: str = "",
    diagnosis: str = "",
):
    """
    Generate a Medical Certificate PDF for a patient.

    Parameters:
    - days_unfit: number of days patient is certified unfit for duty
    - doctor_name: name of doctor issuing certificate
    - clinic_name: clinic name

    Returns the path to the generated PDF.
    """
    file_path = f"output/MC_{patient_id}_{datetime.now().strftime('%Y%m%d%H%M%S')}.pdf"
    c = canvas.Canvas(file_path, pagesize=A4)
    c.setFont("Helvetica", 12)

    # Header
    c.drawString(100, 800, "Medical Certificate")

    # Patient info
    c.drawString(
        100,
        780,
        f"Patient: {patient_data.get('first_name', '')} {patient_data.get('last_name', '')}"
    )
    c.drawString(100, 760, f"Date: {datetime.now().strftime('%Y-%m-%d')}")
    c.drawString(100, 740, f"Clinic: {clinic_name}")


    # Diagnosis
    if diagnosis:
        c.drawString(100, 720, f"Diagnosis: {diagnosis}")
        cert_y = 700
    else:
        cert_y = 720

    # Certification text
    c.drawString(
        100,
        cert_y,
        f"This is to certify that the patient is unfit for duty for {days_unfit} day(s)."
    )

    # Doctor info
    if doctor_name:
        c.drawString(100, 700, f"Doctor: {doctor_name}")

    c.showPage()
    c.save()
    return file_path


def create_referral_letter(
    clinic_id: str,
    patient_id: str,
    patient_data: dict,
    specialist_name: str = "",
    reason: str = "Further evaluation",
    doctor_name: str = "",
    clinic_name: str = "",
):
    """
    Generate a Referral Letter PDF for a patient.

    Parameters:
    - specialist_name: name of specialist to refer patient to
    - reason: reason for referral
    - doctor_name: name of doctor issuing referral
    - clinic_name: clinic name

    Returns the path to the generated PDF.
    """
    file_path = f"output/Referral_{patient_id}_{datetime.now().strftime('%Y%m%d%H%M%S')}.pdf"
    c = canvas.Canvas(file_path, pagesize=A4)
    c.setFont("Helvetica", 12)

    # Header
    c.drawString(100, 800, "Referral Letter")

    # Patient info
    c.drawString(
        100,
        780,
        f"Patient: {patient_data.get('first_name', '')} {patient_data.get('last_name', '')}"
    )
    c.drawString(100, 760, f"Date: {datetime.now().strftime('%Y-%m-%d')}")
    c.drawString(100, 740, f"Clinic: {clinic_name}")

    # Referral text
    referral_text = f"Referred to {specialist_name or 'specialist'} for {reason}."
    c.drawString(100, 720, referral_text)

    # Doctor info
    if doctor_name:
        c.drawString(100, 700, f"Doctor: {doctor_name}")

    c.showPage()
    c.save()
    return file_path
