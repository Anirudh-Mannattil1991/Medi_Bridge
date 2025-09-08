import streamlit as st
import time
from datetime import datetime
from typing import Optional
from src.database_manager import DatabaseManager
from src.aws_services import generate_presigned_url, list_files_in_s3, upload_to_s3
from src.ai_agent import HealthcareAgent

def stream_response(text):
    for word in text.split(" "):
        yield word + " "
        time.sleep(0.02)

def handle_agent_response(response, orig_prompt):
    """Handle special agent actions (e.g., MC, referral forms). Returns True if handled, else False."""
    # Handle MC details request (user-friendly)
    if isinstance(response, dict) and response.get('action') == 'request_mc_details':
        st.session_state.pending_action = 'mc'
        st.session_state.pending_fields = response['fields']
        st.session_state.pending_prompt = orig_prompt
        st.session_state.pending_kwargs = {}
        st.info(response.get('message', 'Please provide details for the medical certificate.'))
        with st.form(key='mc_form'):
            days_unfit = st.text_input('Days Unfit', placeholder='e.g. 2')
            diagnosis = st.text_input('Diagnosis', placeholder='e.g. Migraine')
            submitted = st.form_submit_button('Submit')
            if submitted:
                agent = HealthcareAgent()
                try:
                    result = agent(
                        st.session_state.pending_prompt,
                        clinic_id=st.session_state.get('clinic_id'),
                        patient_id=st.session_state.get('patient_id'),
                        patient_name=st.session_state.get('patient_choice'),
                        days_unfit=days_unfit,
                        diagnosis=diagnosis
                    )
                except Exception as e:
                    result = f"❌ Agent error: {e}"
                # Show download link if result is a presigned S3 URL
                if isinstance(result, str) and result.startswith('http') and 'amazonaws.com' in result:
                    st.success('✅ Medical Certificate generated!')
                    st.markdown(f"[Download Medical Certificate PDF]({result})")
                else:
                    st.write_stream(stream_response(str(result)))
                st.session_state.messages.append({"role": "assistant", "content": str(result)})
                st.session_state.pending_action = None
                st.session_state.pending_fields = None
                st.session_state.pending_prompt = None
                st.session_state.pending_kwargs = {}
        return True
    # Handle referral details request (user-friendly)
    elif isinstance(response, dict) and response.get('action') == 'request_referral_details':
        st.session_state.pending_action = 'referral'
        st.session_state.pending_fields = response['fields']
        st.session_state.pending_prompt = orig_prompt
        st.session_state.pending_kwargs = {}
        st.info(response.get('message', 'Please provide details for the referral letter.'))
        with st.form(key='referral_form'):
            specialist_name = st.text_input('Specialist Name', placeholder='e.g. Cardiologist')
            reason = st.text_input('Reason for Referral', placeholder='e.g. Further evaluation')
            submitted = st.form_submit_button('Submit')
            if submitted:
                agent = HealthcareAgent()
                try:
                    result = agent(
                        st.session_state.pending_prompt,
                        clinic_id=st.session_state.get('clinic_id'),
                        patient_id=st.session_state.get('patient_id'),
                        patient_name=st.session_state.get('patient_choice'),
                        specialist_name=specialist_name,
                        reason=reason
                    )
                except Exception as e:
                    result = f"❌ Agent error: {e}"
                # Show download link if result is a presigned S3 URL
                if isinstance(result, str) and result.startswith('http') and 'amazonaws.com' in result:
                    st.success('✅ Referral Letter generated!')
                    st.markdown(f"[Download Referral Letter PDF]({result})")
                else:
                    st.write_stream(stream_response(str(result)))
                st.session_state.messages.append({"role": "assistant", "content": str(result)})
                st.session_state.pending_action = None
                st.session_state.pending_fields = None
                st.session_state.pending_prompt = None
                st.session_state.pending_kwargs = {}
        return True
    # Handle appointment date request
    elif isinstance(response, dict) and response.get('action') == 'request_appointment_date':
        st.session_state.pending_action = 'appointment'
        st.session_state.pending_fields = response['fields']
        st.session_state.pending_prompt = orig_prompt
        st.info(response.get('message', 'Please provide the appointment date.'))
        with st.form(key='appointment_form'):
            appointment_date = st.date_input('Appointment Date')
            submitted = st.form_submit_button('Submit')
            if submitted:
                agent = HealthcareAgent()
                try:
                    result = agent(
                        st.session_state.pending_prompt,
                        clinic_id=st.session_state.get('clinic_id'),
                        patient_id=st.session_state.get('patient_id'),
                        patient_name=st.session_state.get('patient_choice'),
                        date=str(appointment_date)
                    )
                except Exception as e:
                    result = f"❌ Agent error: {e}"
                st.write_stream(stream_response(str(result)))
                st.session_state.messages.append({"role": "assistant", "content": str(result)})
                st.session_state.pending_action = None
                st.session_state.pending_fields = None
                st.session_state.pending_prompt = None
        return True
    # Handle any other agent dict response (user-friendly message)
    elif isinstance(response, dict):
        # Show the message in a nice info box, and list required fields if present
        msg = response.get('message') or str(response)
        st.info(msg)
        if 'fields' in response and isinstance(response['fields'], list):
            st.markdown('**Required fields:** ' + ', '.join(response['fields']))
        return True
    return False

# Page config
st.set_page_config(
    page_title="Healthcare AI Agent",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.title("🏥 NUHS Patient Management Portal")

# -----------------------------
# Sidebar - Clinic and Patient Selection
# -----------------------------
st.sidebar.header("🏥 Select Clinic & Patient")
clinics = DatabaseManager.get_all_clinics()
clinic_names = [c.get("clinic_name", c.get("clinic_id")) for c in clinics]
clinic_choice = st.sidebar.selectbox("Select Clinic", clinic_names, key="clinic_selectbox")

clinic_id: Optional[str] = None
for c in clinics:
    if c.get("clinic_name", c.get("clinic_id")) == clinic_choice:
        clinic_id = c.get("clinic_id")
        break

patients = DatabaseManager.get_patients_by_clinic(clinic_id) if clinic_id else []
patient_names = [f"{p.get('first_name', '')} {p.get('last_name', '')}" for p in patients]
patient_choice = st.sidebar.selectbox("Select Patient", patient_names, key="patient_selectbox")

patient_id: Optional[str] = None
for p in patients:
    if f"{p.get('first_name', '')} {p.get('last_name', '')}" == patient_choice:
        patient_id = p.get("patient_id")
        break

st.sidebar.info(f"Selected Patient: **{patient_choice or 'None'}**")

# Store in session_state for agent forms
st.session_state['clinic_id'] = clinic_id
st.session_state['patient_id'] = patient_id
st.session_state['patient_choice'] = patient_choice

# Add doctor info to sidebar if patient selected
if patient_id and clinic_id:
    patient_data = DatabaseManager.get_patient_by_id(patient_id, clinic_id)
    if patient_data:
        primary_doctor = patient_data.get('primary_doctor', 'Not assigned')
        urgent_status = "🚨 URGENT" if patient_data.get('urgent', False) else "✅ Normal"
        st.sidebar.markdown(f"**Doctor:** {primary_doctor}")
        st.sidebar.markdown(f"**Status:** {urgent_status}")

# Initialize chat history in session state
if "messages" not in st.session_state:
    st.session_state.messages = []

# Create main layout with tabs
if patient_id and clinic_id:
    tab1, tab2, tab3, tab4, tab5 = st.tabs(["💬 AI Chat", "📊 Patient Data", "📄 Documents", "⚙️ Management", "📈 Analytics"])
    
    with tab1:
        # AI Chat Interface
        st.header("🤖 AI Medical Assistant")
        
        # Display chat messages from history
        for message in st.session_state.messages:
            with st.chat_message(message["role"]):
                st.markdown(message["content"])

        # Sample Prompts
        sample_prompts = [
            "Generate a medical certificate for this patient.",
            "Write a referral letter to cardiology.",
            "Summarize this patient's last visit.",
            "List all allergies and chronic conditions.",
            "What are the key risks for this patient?",
            "Schedule a follow-up appointment for next week.",
            "Show me the patient's medication history.",
            "Set this patient as urgent.",
            "Draft a discharge summary.",
            "Show patient demographics and contact info."
        ]
        
        if "main_chat_input" not in st.session_state:
            st.session_state["main_chat_input"] = ""
            
        with st.expander("💡 Sample Prompts (click to use)"):
            cols = st.columns(2)
            for i, prompt in enumerate(sample_prompts):
                with cols[i % 2]:
                    if st.button(prompt, key=f"sample_{i}"):
                        st.session_state["main_chat_input"] = prompt

        # Chat input
        chat_col1, chat_col2 = st.columns([5,1])
        with chat_col1:
            user_prompt = st.text_input("How can I help you today?", value=st.session_state["main_chat_input"], key="main_chat_input_box")
        with chat_col2:
            send_clicked = st.button("Send", key="send_chat_btn")

        if send_clicked and user_prompt and user_prompt.strip():
            st.session_state["main_chat_input"] = ""  # Clear after send
            st.session_state.messages.append({"role": "user", "content": user_prompt})
            with st.chat_message("user"):
                st.markdown(user_prompt)

            with st.chat_message("assistant"):
                with st.spinner("Thinking..."):
                    agent = HealthcareAgent()
                    try:
                        response = agent(
                            user_prompt,
                            clinic_id=clinic_id,
                            patient_id=patient_id,
                            patient_name=patient_choice
                        )
                    except Exception as e:
                        response = f"❌ Agent error: {e}"
                    
                    # Handle interactive MC/referral and user-friendly dicts
                    if not handle_agent_response(response, user_prompt):
                        # Show download link if response is a presigned S3 URL
                        if isinstance(response, str) and response.startswith('http') and 'amazonaws.com' in response:
                            st.success('✅ Document generated!')
                            st.write(f"Download PDF: {response}")
                        else:
                            # Always show as plain text, stripping Markdown formatting
                            import re
                            # Remove markdown and collapse to a single line of plain text
                            plain_text = re.sub(r'[#*_`\[\]()>\-|]', '', str(response))
                            plain_text = re.sub(r'\s+', ' ', plain_text).strip()
                            st.write_stream(stream_response(plain_text))
                        st.session_state.messages.append({"role": "assistant", "content": str(response)})

    with tab2:
        # Patient Data Management
        st.header("👤 Patient Information")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("📝 Patient Notes")
            notes = DatabaseManager.get_patient_notes(patient_id, clinic_id)
            st.text_area("Current Notes", value=notes, height=100, key="notes_display", disabled=True)
            with st.form(key="notes_form"):
                new_notes = st.text_area("Edit/Add Notes", value=notes, height=100)
                if st.form_submit_button("💾 Save Notes"):
                    DatabaseManager.set_patient_notes(patient_id, clinic_id, new_notes)
                    st.success("Notes updated!")
                    st.rerun()

            st.subheader("🩺 Recent Vitals")
            vitals = DatabaseManager.get_recent_vitals(patient_id, clinic_id)
            if vitals:
                for k, v in vitals.items():
                    st.markdown(f"- **{k}:** {v}")
            else:
                st.info("No vitals recorded.")
            with st.form(key="vitals_form"):
                bp = st.text_input("BP (e.g. 120/80)", value=vitals.get("BP", ""))
                hr = st.text_input("HR (bpm)", value=str(vitals.get("HR", "")))
                temp = st.text_input("Temp (°C)", value=str(vitals.get("Temp", "")))
                if st.form_submit_button("💾 Save Vitals"):
                    new_vitals = {"BP": bp, "HR": hr, "Temp": temp}
                    DatabaseManager.set_recent_vitals(patient_id, clinic_id, new_vitals)
                    st.success("Vitals updated!")
                    st.rerun()

        with col2:
            st.subheader("🏠 Demographics")
            demographics = DatabaseManager.get_demographics(patient_id, clinic_id)
            st.text_input("Address", value=demographics.get("address", ""), key="demo_address_display", disabled=True)
            st.text_input("Phone", value=demographics.get("phone", ""), key="demo_phone_display", disabled=True)
            st.text_input("Insurance", value=demographics.get("insurance", ""), key="demo_insurance_display", disabled=True)
            
            with st.form(key="demographics_form"):
                address = st.text_input("Address", value=demographics.get("address", ""))
                phone = st.text_input("Phone", value=demographics.get("phone", ""))
                insurance = st.text_input("Insurance", value=demographics.get("insurance", ""))
                if st.form_submit_button("💾 Save Demographics"):
                    DatabaseManager.set_demographics(patient_id, clinic_id, address or "", phone or "", insurance or "")
                    st.success("Demographics updated!")
                    st.rerun()

            st.subheader("⚠️ Alerts & Flags")
            alerts = DatabaseManager.get_alerts(patient_id, clinic_id)
            if alerts:
                for alert in alerts:
                    st.warning(f"🚨 {alert}")
            else:
                st.info("No active alerts.")
            
            with st.form(key="alerts_form"):
                new_alert = st.text_input("Add Alert")
                if st.form_submit_button("🚨 Add Alert"):
                    if new_alert.strip():
                        current_alerts = DatabaseManager.get_alerts(patient_id, clinic_id)
                        current_alerts.append(new_alert.strip())
                        DatabaseManager.set_alerts(patient_id, clinic_id, current_alerts)
                        st.success("Alert added!")
                        st.rerun()
            
            # Clear all alerts button
            if alerts and st.button("🗑️ Clear All Alerts"):
                DatabaseManager.set_alerts(patient_id, clinic_id, [])
                st.success("All alerts cleared!")
                st.rerun()

        # Lab Results Section
        st.subheader("🧪 Lab Results")
        lab_results = DatabaseManager.get_lab_results(patient_id, clinic_id)
        if lab_results:
            lab_df = st.dataframe(lab_results, use_container_width=True)
        else:
            st.info("No lab results recorded.")
        
        with st.form(key="lab_form"):
            st.write("Add New Lab Result")
            col1, col2, col3 = st.columns(3)
            with col1:
                test_name = st.text_input("Test Name")
            with col2:
                test_value = st.text_input("Value")
            with col3:
                test_unit = st.text_input("Unit")
            if st.form_submit_button("🧪 Add Lab Result"):
                if test_name and test_value:
                    current_labs = DatabaseManager.get_lab_results(patient_id, clinic_id)
                    new_lab = {"test": test_name, "value": test_value, "unit": test_unit, "date": "2025-09-08"}
                    current_labs.append(new_lab)
                    DatabaseManager.set_lab_results(patient_id, clinic_id, current_labs)
                    st.success("Lab result added!")
                    st.rerun()

    with tab3:
        # Document Management
        st.header("📄 Document Management")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("📤 Upload New Document")
            uploaded_file = st.file_uploader("Choose a file", type=['pdf', 'txt', 'docx', 'jpg', 'png'], key="doc_upload")
            if uploaded_file is not None:
                file_bytes = uploaded_file.read()
                file_name = uploaded_file.name
                s3_key = f"{clinic_id}/{patient_id}/{file_name}"
                try:
                    upload_to_s3(file_bytes, s3_key)
                    DatabaseManager.add_document_to_patient(patient_id, clinic_id, file_name, s3_key)
                    st.success(f"✅ Uploaded {file_name}!")
                    st.rerun()
                except Exception as e:
                    st.error(f"❌ Upload failed: {e}")
        
        with col2:
            st.subheader("📋 Existing Documents")
            files = list_files_in_s3(prefix=f"{clinic_id}/{patient_id}/")
            if files:
                for file_key in files:
                    url = generate_presigned_url(file_key)
                    col_a, col_b = st.columns([3, 1])
                    with col_a:
                        st.markdown(f"📄 [{file_key.split('/')[-1]}]({url})")
                    with col_b:
                        if st.button("🔗", key=f"link_{file_key}", help="Copy link"):
                            st.code(url, language="text")
            else:
                st.info("No documents found.")

    with tab4:
        # Management & Tasks
        st.header("⚙️ Patient Management")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("📋 Tasks")
            tasks = DatabaseManager.get_tasks(patient_id, clinic_id)
            
            if tasks:
                for i, task in enumerate(tasks):
                    col_task, col_status = st.columns([3, 1])
                    with col_task:
                        task_text = task.get('task', task) if isinstance(task, dict) else task
                        st.write(f"• {task_text}")
                    with col_status:
                        if isinstance(task, dict):
                            status = "✅" if task.get('done', False) else "⏳"
                            st.write(status)
            else:
                st.info("No tasks assigned.")
            
            with st.form(key="tasks_form"):
                new_task = st.text_input("Add New Task")
                if st.form_submit_button("➕ Add Task"):
                    if new_task.strip():
                        current_tasks = DatabaseManager.get_tasks(patient_id, clinic_id)
                        current_tasks.append({"task": new_task.strip(), "done": False})
                        DatabaseManager.set_tasks(patient_id, clinic_id, current_tasks)
                        st.success("Task added!")
                        st.rerun()
            
            if tasks and st.button("✅ Mark All Complete"):
                updated_tasks = []
                for task in tasks:
                    if isinstance(task, dict):
                        task['done'] = True
                        updated_tasks.append(task)
                    else:
                        updated_tasks.append({"task": task, "done": True})
                DatabaseManager.set_tasks(patient_id, clinic_id, updated_tasks)
                st.success("All tasks marked complete!")
                st.rerun()

        with col2:
            st.subheader("📅 Appointments")
            next_appointment = DatabaseManager.get_next_appointment(patient_id, clinic_id)
            if next_appointment:
                st.info(f"📅 Next appointment: {next_appointment}")
            else:
                st.info("No appointment scheduled.")
            
            with st.form(key="appointment_form"):
                appointment_date = st.date_input("Schedule Next Appointment")
                if st.form_submit_button("📅 Schedule"):
                    DatabaseManager.set_next_appointment(patient_id, clinic_id, str(appointment_date))
                    st.success(f"Appointment scheduled for {appointment_date}!")
                    st.rerun()

            st.subheader("🚨 Urgent Status")
            urgent_status = DatabaseManager.get_urgent_flag(patient_id, clinic_id)
            if urgent_status:
                st.error("🚨 Patient is flagged as URGENT")
                if st.button("✅ Clear Urgent Flag"):
                    DatabaseManager.set_urgent_flag(patient_id, clinic_id, False)
                    st.success("Urgent flag cleared!")
                    st.rerun()
            else:
                st.success("✅ Patient status is normal")
                if st.button("🚨 Set as Urgent"):
                    DatabaseManager.set_urgent_flag(patient_id, clinic_id, True)
                    st.warning("Patient flagged as urgent!")
                    st.rerun()

            st.subheader("💬 Messages")
            messages = DatabaseManager.get_messages(patient_id, clinic_id)
            if messages:
                for msg in messages[-3:]:  # Show last 3 messages
                    st.chat_message("user").write(f"**{msg.get('from', 'Unknown')}:** {msg.get('text', msg.get('content', ''))}")
            else:
                st.info("No messages.")
            
            with st.form(key="message_form"):
                sender = st.text_input("From", value="Dr. Assistant")
                message_text = st.text_area("Message")
                if st.form_submit_button("💬 Send Message"):
                    if message_text.strip():
                        DatabaseManager.add_message(patient_id, clinic_id, sender, message_text)
                        st.success("Message sent!")
                        st.rerun()

    with tab5:
        # Analytics and Reports
        st.header("📈 Analytics & Reports")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("📊 Patient Summary")
            patient_data = DatabaseManager.get_patient_by_id(patient_id, clinic_id)
            if patient_data:
                st.metric("Allergies", len(patient_data.get('allergies', [])))
                st.metric("Chronic Conditions", len(patient_data.get('chronic_conditions', [])))
                st.metric("Documents", len(patient_data.get('documents', [])))
                st.metric("Lab Results", len(patient_data.get('lab_results', [])))
        
        with col2:
            st.subheader("📋 Audit Log")
            audit_log = DatabaseManager.get_audit_log(patient_id, clinic_id)
            if audit_log:
                for entry in audit_log[-5:]:  # Show last 5 entries
                    if isinstance(entry, dict):
                        st.text(f"• {entry.get('action', 'Unknown action')} by {entry.get('by', 'Unknown')}")
                    else:
                        st.text(f"• {entry}")
            else:
                st.info("No audit entries.")
            
            if st.button("📝 Add Audit Entry"):
                DatabaseManager.add_audit_log(patient_id, clinic_id, f"Manual entry added on {datetime.now().strftime('%Y-%m-%d %H:%M')}")
                st.success("Audit entry added!")
                st.rerun()

        # Discharge Summary
        st.subheader("📄 Discharge Summary")
        discharge_summary = DatabaseManager.get_discharge_summary(patient_id, clinic_id)
        if discharge_summary:
            st.text_area("Current Discharge Summary", value=discharge_summary, height=100, disabled=True)
        else:
            st.info("No discharge summary.")
        
        with st.form(key="discharge_form"):
            new_summary = st.text_area("Edit Discharge Summary", value=discharge_summary, height=100)
            if st.form_submit_button("💾 Save Discharge Summary"):
                DatabaseManager.set_discharge_summary(patient_id, clinic_id, new_summary)
                st.success("Discharge summary updated!")
                st.rerun()

else:
    # No patient selected - show welcome screen
    st.info("👈 Please select a clinic and patient from the sidebar to get started.")
    
    # Show available clinics and patients
    if clinic_id:
        patients = DatabaseManager.get_patients_by_clinic(clinic_id)
        if patients:
            st.subheader(f"Patients in {clinic_choice}:")
            for patient in patients:
                name = f"{patient.get('first_name', '')} {patient.get('last_name', '')}"
                urgent = "🚨" if patient.get('urgent', False) else "✅"
                st.write(f"{urgent} {name}")
        else:
            st.warning("No patients found in this clinic.")
    
    # Quick stats
    all_clinics = DatabaseManager.get_all_clinics()
    st.subheader("📊 System Overview")
    st.metric("Total Clinics", len(all_clinics))
    
    total_patients = 0
    for clinic in all_clinics:
        patients_in_clinic = DatabaseManager.get_patients_by_clinic(clinic['clinic_id'])
        total_patients += len(patients_in_clinic)
    st.metric("Total Patients", total_patients)
