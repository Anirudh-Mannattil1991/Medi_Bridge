
# Refactored for Strands Agents SDK
from typing import Optional
from strands import Agent
from src.aws_services import generate_ai_summary, upload_to_s3, BUCKET_NAME, generate_presigned_url
from src.document_generator import create_medical_certificate, create_referral_letter
from src.database_manager import DatabaseManager
import os


# Strands Agent for healthcare tasks: patient data, allergies, chronic conditions, document generation, AI summary.
class HealthcareAgent(Agent):
    def __call__(self, prompt, clinic_id=None, patient_id=None, patient_name=None, **kwargs):
        prompt_l = prompt.lower()
        # Urgent case flagging
        if "urgent" in prompt_l or "emergency" in prompt_l:
            if not clinic_id or not patient_id:
                return "❌ clinic_id and patient_id are required."
            if "set" in prompt_l or "flag" in prompt_l or "mark" in prompt_l:
                ok = DatabaseManager.set_urgent_flag(patient_id, clinic_id, True)
                return "✅ Patient flagged as urgent." if ok else "❌ Failed to flag as urgent."
            elif "clear" in prompt_l or "remove" in prompt_l or "unflag" in prompt_l:
                ok = DatabaseManager.set_urgent_flag(patient_id, clinic_id, False)
                return "✅ Urgent flag removed." if ok else "❌ Failed to remove urgent flag."
            else:
                # Just check status if no action specified
                is_urgent = DatabaseManager.get_urgent_flag(patient_id, clinic_id)
                return "🚨 Patient is flagged as urgent!" if is_urgent else "✅ Patient is not flagged as urgent."

        # Patient summary (AI-driven)
        if "summary" in prompt_l:
            if not clinic_id or not patient_id:
                return "❌ clinic_id and patient_id are required."
            patient = DatabaseManager.get_patient_by_id(patient_id, clinic_id)
            if not patient:
                return "No patient found."
            summary = generate_ai_summary(str(patient))
            return summary or "No summary available."

        # Medication history
        if "medication" in prompt_l or "med history" in prompt_l or "drug" in prompt_l:
            return self.get_patient_medication_history(clinic_id, patient_id)

        # Appointment scheduling
        if "appointment" in prompt_l or "follow up" in prompt_l:
            if not clinic_id or not patient_id:
                return "❌ clinic_id and patient_id are required."
            if "set" in prompt_l or "schedule" in prompt_l:
                date_str = kwargs.get("date")
                
                # Handle "next week" automatically
                if "next week" in prompt_l and not date_str:
                    from datetime import datetime, timedelta
                    next_week = datetime.now() + timedelta(days=7)
                    date_str = next_week.strftime("%Y-%m-%d")
                
                if not date_str:
                    return {"action": "request_appointment_date", "fields": ["date"], "message": "Please provide the next appointment date (YYYY-MM-DD)."}
                
                ok = DatabaseManager.set_next_appointment(patient_id, clinic_id, date_str)
                return f"✅ Next appointment scheduled for {date_str}." if ok else "❌ Failed to set appointment."
            else:
                # Just show current appointment
                date = DatabaseManager.get_next_appointment(patient_id, clinic_id)
                return f"📅 Next appointment: {date}" if date else "No appointment scheduled."

        # Allergy and chronic conditions combined query
        if ("allerg" in prompt_l and "chronic" in prompt_l) or ("list all" in prompt_l and ("allerg" in prompt_l or "condition" in prompt_l)):
            allergies = self.get_patient_allergy_history(clinic_id, patient_id)
            chronic = self.get_patient_chronic_conditions(clinic_id, patient_id)
            return f"**Allergies:** {allergies}\n**Chronic Conditions:** {chronic}"

        # Patient risks query
        if "risk" in prompt_l or ("key" in prompt_l and "risk" in prompt_l):
            return self.get_patient_risks(clinic_id, patient_id)

        # Demographics and contact info
        if "demographic" in prompt_l or "contact" in prompt_l or "address" in prompt_l or "phone" in prompt_l:
            return self.get_patient_demographics(clinic_id, patient_id)

        # Allergy
        if "allerg" in prompt_l:
            return self.get_patient_allergy_history(clinic_id, patient_id)

        # Chronic
        if "chronic" in prompt_l:
            return self.get_patient_chronic_conditions(clinic_id, patient_id)

        # Visit history and last visit summary
        if "last visit" in prompt_l or "recent visit" in prompt_l:
            return self.get_last_visit_summary(clinic_id, patient_id)
        if "history" in prompt_l:
            return self.get_patient_visit_history(clinic_id, patient_id)

        # Discharge summary
        if "discharge" in prompt_l and "summary" in prompt_l:
            return self.get_discharge_summary(clinic_id, patient_id)

        # Interactive MC (more flexible matching) - simplified for immediate response
        if any(keyword in prompt_l for keyword in ["mc", "medical certificate", "sick leave", "certificate", "generate a medical certificate"]):
            days_unfit = kwargs.get("days_unfit", 2)  # Default to 2 days
            diagnosis = kwargs.get("diagnosis", "Upper respiratory tract infection")  # Default diagnosis
            doctor_name = kwargs.get("doctor_name", "Dr. Medical Officer")
            clinic_name = kwargs.get("clinic_name", "Medi_Bridge Clinic")
            
            # Always generate immediately with defaults - no forms needed for sample prompts
            try:
                return self.create_medical_certificate(clinic_id, patient_id, days_unfit=int(days_unfit), doctor_name=doctor_name, clinic_name=clinic_name, diagnosis=diagnosis)
            except Exception as e:
                return f"❌ Error generating MC: {e}"

        # Interactive Referral (more flexible matching) - simplified for immediate response
        if any(keyword in prompt_l for keyword in ["referral", "refer", "specialist", "referral letter", "write a referral"]):
            specialist_name = kwargs.get("specialist_name", "Cardiologist")  # Default specialist
            reason = kwargs.get("reason", "Further evaluation and management")  # Default reason
            doctor_name = kwargs.get("doctor_name", "Dr. Medical Officer")
            clinic_name = kwargs.get("clinic_name", "Medi_Bridge Clinic")
            
            # Extract specialist from prompt if mentioned
            if "cardiology" in prompt_l or "cardiologist" in prompt_l:
                specialist_name = "Cardiologist"
                reason = "Cardiac evaluation and management"
            elif "neurology" in prompt_l or "neurologist" in prompt_l:
                specialist_name = "Neurologist"
                reason = "Neurological evaluation and management"
            elif "dermatology" in prompt_l or "dermatologist" in prompt_l:
                specialist_name = "Dermatologist"
                reason = "Dermatological evaluation and management"
            
            # Always generate immediately with defaults
            try:
                return self.create_referral_letter(clinic_id, patient_id, specialist_name=specialist_name, reason=reason, doctor_name=doctor_name, clinic_name=clinic_name)
            except Exception as e:
                return f"❌ Error generating referral: {e}"

        # Fallback: Use LLM for open-ended queries (ChatGPT-like behavior)
        if clinic_id and patient_id:
            patient = DatabaseManager.get_patient_by_id(patient_id, clinic_id)
            context = f"Patient data: {patient}\nQuery: {prompt}"
            result = generate_ai_summary(context)
            return result if result is not None else "[No response from model]"
        # If no patient/clinic context, just answer the prompt as a general medical chatbot
        result = generate_ai_summary(prompt)
        return result if result is not None else "[No response from model]"

    def get_patient_medication_history(self, clinic_id: Optional[str], patient_id: Optional[str]) -> str:
        if not clinic_id or not patient_id:
            return "❌ clinic_id and patient_id are required."
        meds = DatabaseManager.get_medications_by_patient(patient_id, clinic_id)
        if not meds:
            return "No medication history found."
        lines = [f"{m.get('name', 'Unknown')} {m.get('dose', '')} ({m.get('start', '')} to {m.get('end', '')})" for m in meds]
        return "\n".join(lines)

    def generate_patient_summary(self, clinic_id: Optional[str], patient_id: Optional[str]) -> str:
        if not clinic_id or not patient_id:
            return "❌ clinic_id and patient_id are required."
        patient = DatabaseManager.get_patient_by_id(patient_id, clinic_id)
        if not patient:
            return "No patient found."
        summary = generate_ai_summary(patient)
        return summary or "No summary available."


    def get_patient_data(self, clinic_id: Optional[str], patient_id: Optional[str]) -> dict:
        if not clinic_id or not patient_id:
            return {"error": "clinic_id and patient_id are required."}
        patient = DatabaseManager.get_patient_by_id(patient_id, clinic_id)
        if not patient:
            return {}
        visits = DatabaseManager.get_visits_by_patient(patient_id, clinic_id)
        patient["visits"] = visits
        return patient


    def get_patient_allergy_history(self, clinic_id: Optional[str], patient_id: Optional[str]) -> str:
        if not clinic_id or not patient_id:
            return "❌ clinic_id and patient_id are required."
        patient = DatabaseManager.get_patient_by_id(patient_id, clinic_id)
        if not patient:
            return "No patient found."
        allergies = patient.get("allergies", [])
        return ", ".join(allergies) if allergies else "No known allergies."


    def get_patient_chronic_conditions(self, clinic_id: Optional[str], patient_id: Optional[str]) -> str:
        if not clinic_id or not patient_id:
            return "❌ clinic_id and patient_id are required."
        patient = DatabaseManager.get_patient_by_id(patient_id, clinic_id)
        if not patient:
            return "No patient found."
        chronic = patient.get("chronic_conditions", [])
        return ", ".join(chronic) if chronic else "No chronic conditions."

    def get_patient_risks(self, clinic_id: Optional[str], patient_id: Optional[str]) -> str:
        if not clinic_id or not patient_id:
            return "❌ clinic_id and patient_id are required."
        patient = DatabaseManager.get_patient_by_id(patient_id, clinic_id)
        if not patient:
            return "No patient found."
        
        risks = []
        # Check urgent status
        if patient.get('urgent', False):
            risks.append("🚨 URGENT - Patient flagged for immediate attention")
        
        # Check allergies
        allergies = patient.get('allergies', [])
        if allergies:
            risks.append(f"⚠️ Allergies: {', '.join(allergies)}")
        
        # Check chronic conditions
        chronic = patient.get('chronic_conditions', [])
        if chronic:
            risks.append(f"📋 Chronic conditions: {', '.join(chronic)}")
        
        # Check recent vitals for concerning values
        vitals = patient.get('recent_vitals', {})
        if vitals.get('BP'):
            bp = vitals['BP']
            if '/' in bp:
                try:
                    systolic = int(bp.split('/')[0])
                    if systolic > 140:
                        risks.append(f"⚠️ High blood pressure: {bp}")
                except:
                    pass
        
        return '\n'.join(risks) if risks else "✅ No significant risks identified."

    def get_patient_demographics(self, clinic_id: Optional[str], patient_id: Optional[str]) -> str:
        if not clinic_id or not patient_id:
            return "❌ clinic_id and patient_id are required."
        patient = DatabaseManager.get_patient_by_id(patient_id, clinic_id)
        if not patient:
            return "No patient found."
        
        demographics = []
        demographics.append(f"**Name:** {patient.get('first_name', '')} {patient.get('last_name', '')}")
        demographics.append(f"**Patient ID:** {patient.get('patient_id', 'N/A')}")
        
        # Get demographics data
        demo_data = patient.get('demographics', {})
        if not demo_data:
            # Fallback to direct fields
            demo_data = {
                'address': patient.get('address', ''),
                'phone': patient.get('phone', ''),
                'insurance': patient.get('insurance', '')
            }
        
        demographics.append(f"**Address:** {demo_data.get('address', 'Not provided')}")
        demographics.append(f"**Phone:** {demo_data.get('phone', 'Not provided')}")
        demographics.append(f"**Insurance:** {demo_data.get('insurance', 'Not provided')}")
        demographics.append(f"**Primary Doctor:** {patient.get('primary_doctor', 'Not assigned')}")
        
        return '\n'.join(demographics)

    def get_last_visit_summary(self, clinic_id: Optional[str], patient_id: Optional[str]) -> str:
        if not clinic_id or not patient_id:
            return "❌ clinic_id and patient_id are required."
        patient = DatabaseManager.get_patient_by_id(patient_id, clinic_id)
        if not patient:
            return "No patient found."
        
        # Get recent notes and visit information
        notes = patient.get('notes', 'No visit notes available.')
        vitals = patient.get('recent_vitals', {})
        visit_reason = patient.get('visit_reason', 'Not specified')
        
        summary = []
        summary.append(f"**Last Visit Summary for {patient.get('first_name', '')} {patient.get('last_name', '')}**")
        summary.append(f"**Visit Reason:** {visit_reason}")
        summary.append(f"**Notes:** {notes}")
        
        if vitals:
            summary.append("**Recent Vitals:**")
            for vital, value in vitals.items():
                summary.append(f"  - {vital}: {value}")
        
        # Include any urgent flags or alerts
        if patient.get('urgent', False):
            summary.append("🚨 **URGENT FLAG SET**")
        
        return '\n'.join(summary)

    def get_discharge_summary(self, clinic_id: Optional[str], patient_id: Optional[str]) -> str:
        if not clinic_id or not patient_id:
            return "❌ clinic_id and patient_id are required."
        
        # Try to get from database first
        discharge_summary = DatabaseManager.get_discharge_summary(patient_id, clinic_id)
        if discharge_summary:
            return f"**Discharge Summary:**\n{discharge_summary}"
        else:
            return "No discharge summary available for this patient."


    def get_patient_visit_history(self, clinic_id: Optional[str], patient_id: Optional[str]) -> str:
        if not clinic_id or not patient_id:
            return "❌ clinic_id and patient_id are required."
        visits = DatabaseManager.get_visits_by_patient(patient_id, clinic_id)
        if not visits:
            return "No visits found."
        return "\n".join([f"{v['date']}: {v['notes']}" for v in visits])


    def create_medical_certificate(self, clinic_id: Optional[str], patient_id: Optional[str], days_unfit: int = 2, doctor_name: str = "", clinic_name: str = "", diagnosis: str = "") -> str:
        if not clinic_id or not patient_id:
            return "❌ clinic_id and patient_id are required."
        patient = DatabaseManager.get_patient_by_id(patient_id, clinic_id)
        if not patient:
            return "❌ Patient not found."
        
        # Use template instead of PDF generation
        from datetime import datetime, timedelta
        
        patient_name = f"{patient.get('first_name', '')} {patient.get('last_name', '')}"
        issue_date = datetime.now().strftime("%d/%m/%Y")
        start_date = datetime.now().strftime("%d/%m/%Y")
        end_date = (datetime.now() + timedelta(days=int(days_unfit))).strftime("%d/%m/%Y")
        
        mc_template = f"""
═══════════════════════════════════════════════════════════════
                        MEDICAL CERTIFICATE
═══════════════════════════════════════════════════════════════

Clinic: {clinic_name or "NUHS Family Medicine Clinic"}
Doctor: {doctor_name or "Dr. Medical Officer"}

Date: {issue_date}

TO WHOM IT MAY CONCERN:

This is to certify that:

Patient Name: {patient_name}
NRIC/Passport: XXX-XXX-XXX (Patient ID: {patient_id})

was examined by me today and found to be suffering from:
{diagnosis}

I hereby certify that the above-named patient is UNFIT FOR WORK/DUTY 
from {start_date} to {end_date} (inclusive), a period of {days_unfit} day(s).

The patient is advised to:
- Rest at home
- Avoid strenuous activities  
- Follow prescribed medication regimen
- Return for review if symptoms worsen

This certificate is issued upon request of the patient for the purpose 
of medical leave from work/studies.

═══════════════════════════════════════════════════════════════

Dr. {doctor_name or "Medical Officer"}
Medical Registration No: M12345
{clinic_name or "NUHS Family Medicine Clinic"}

Note: This certificate is valid for the dates specified above only.
═══════════════════════════════════════════════════════════════
"""
        return mc_template


    def create_referral_letter(self, clinic_id: Optional[str], patient_id: Optional[str], specialist_name: str = "", reason: str = "Further evaluation", doctor_name: str = "", clinic_name: str = "") -> str:
        if not clinic_id or not patient_id:
            return "❌ clinic_id and patient_id are required."
        patient = DatabaseManager.get_patient_by_id(patient_id, clinic_id)
        if not patient:
            return "❌ Patient not found."
        
        # Use template instead of PDF generation
        from datetime import datetime
        
        patient_name = f"{patient.get('first_name', '')} {patient.get('last_name', '')}"
        issue_date = datetime.now().strftime("%d/%m/%Y")
        allergies = ", ".join(patient.get('allergies', [])) or "None known"
        medications = ", ".join(patient.get('medications', [])) or "None"
        chronic_conditions = ", ".join(patient.get('chronic_conditions', [])) or "None"
        
        referral_template = f"""
═══════════════════════════════════════════════════════════════
                        REFERRAL LETTER
═══════════════════════════════════════════════════════════════

From: {clinic_name or "NUHS Family Medicine Clinic"}
      {doctor_name or "Dr. Medical Officer"}
      Medical Registration No: M12345

To:   {specialist_name}
      
Date: {issue_date}

Re: {patient_name} (Patient ID: {patient_id})

Dear Colleague,

I am referring the above patient for your specialist opinion and management.

PATIENT DETAILS:
Name: {patient_name}
NRIC/Passport: XXX-XXX-XXX
Patient ID: {patient_id}

REASON FOR REFERRAL:
{reason}

RELEVANT MEDICAL HISTORY:
- Chronic Conditions: {chronic_conditions}
- Current Medications: {medications}
- Known Allergies: {allergies}

CLINICAL FINDINGS:
The patient was seen in our clinic today. Please see attached clinical notes 
and investigation results for detailed findings.

REQUEST:
I would be grateful for your assessment and recommendations for further 
management of this patient. Please advise on:
- Specialist evaluation and diagnosis
- Treatment recommendations
- Follow-up requirements

Thank you for your assistance with this patient's care. I look forward to 
your report and recommendations.

Please do not hesitate to contact me if you require any additional 
information.

Yours sincerely,

═══════════════════════════════════════════════════════════════

Dr. {doctor_name or "Medical Officer"}
Medical Registration No: M12345
{clinic_name or "NUHS Family Medicine Clinic"}
Phone: +65 6XXX XXXX
Email: clinic@nuhs.edu.sg

═══════════════════════════════════════════════════════════════
"""
        return referral_template
