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
    if isinstance(response, dict) and response.get('action') in ['request_mc_details', 'requestmcdetails']:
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
                # Display the medical certificate template
                if isinstance(result, str) and "MEDICAL CERTIFICATE" in result:
                    st.success('✅ Medical Certificate generated!')
                    st.code(result, language="text")
                    # Store formatted response in chat history
                    combined_response = f"✅ Medical Certificate generated!\n\n```\n{result}\n```"
                    st.session_state.messages.append({"role": "assistant", "content": combined_response})
                    # Update session state to trigger cache refresh
                    st.session_state.last_action = f"Generated MC for {st.session_state.get('patient_choice', 'patient')}"
                    st.session_state.action_count += 1
                    clear_cache_on_update()
                else:
                    st.write_stream(stream_response(str(result)))
                    st.session_state.messages.append({"role": "assistant", "content": str(result)})
                st.session_state.pending_action = None
        return True
    
    # Handle referral details request (user-friendly)
    elif isinstance(response, dict) and response.get('action') in ['request_referral_details', 'requestreferraldetails']:
        st.session_state.pending_action = 'referral'
        st.session_state.pending_fields = response['fields']
        st.session_state.pending_prompt = orig_prompt
        st.session_state.pending_kwargs = {}
        st.info(response.get('message', 'Please provide details for the referral letter.'))
        with st.form(key='referral_form'):
            specialist = st.text_input('Specialist Type', placeholder='e.g. Cardiologist')
            reason = st.text_input('Reason for Referral', placeholder='e.g. Chest pain evaluation')
            submitted = st.form_submit_button('Submit')
            if submitted:
                agent = HealthcareAgent()
                try:
                    result = agent(
                        st.session_state.pending_prompt,
                        clinic_id=st.session_state.get('clinic_id'),
                        patient_id=st.session_state.get('patient_id'),
                        patient_name=st.session_state.get('patient_choice'),
                        specialist=specialist,
                        reason=reason
                    )
                except Exception as e:
                    result = f"❌ Agent error: {e}"
                # Display the referral letter template
                if isinstance(result, str) and "REFERRAL LETTER" in result:
                    st.success('✅ Referral Letter generated!')
                    st.code(result, language="text")
                    # Store formatted response in chat history
                    combined_response = f"✅ Referral Letter generated!\n\n```\n{result}\n```"
                    st.session_state.messages.append({"role": "assistant", "content": combined_response})
                    # Update session state to trigger cache refresh
                    st.session_state.last_action = f"Generated referral for {st.session_state.get('patient_choice', 'patient')}"
                    st.session_state.action_count += 1
                    clear_cache_on_update()
                else:
                    st.write_stream(stream_response(str(result)))
                    st.session_state.messages.append({"role": "assistant", "content": str(result)})
                st.session_state.pending_action = None
        return True
    
    # Handle appointment date request (user-friendly)
    elif isinstance(response, dict) and response.get('action') in ['request_appointment_date', 'requestappointmentdate']:
        st.session_state.pending_action = 'appointment'
        st.session_state.pending_fields = response['fields']
        st.session_state.pending_prompt = orig_prompt
        st.session_state.pending_kwargs = {}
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
                        appointment_date=str(appointment_date)
                    )
                except Exception as e:
                    result = f"❌ Agent error: {e}"
                st.write_stream(stream_response(str(result)))
                st.session_state.messages.append({"role": "assistant", "content": str(result)})
                st.session_state.pending_action = None
                st.session_state.pending_prompt = None
        return True
    # Handle any other agent dict response (user-friendly message) - only for interactive forms
    elif isinstance(response, dict) and response.get('action') in ['request_mc_details', 'request_referral_details', 'request_appointment_date', 'requestmcdetails', 'requestreferraldetails', 'requestappointmentdate']:
        # Show the message in a nice info box, and list required fields if present
        msg = response.get('message') or str(response)
        st.info(msg)
        if 'fields' in response and isinstance(response['fields'], list):
            st.markdown('**Required fields:** ' + ', '.join(response['fields']))
        return True
    return False

# Page config
st.set_page_config(
    page_title="Medi_Bridge",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.title("🏥 Medi_Bridge Patient Management Portal")

# Initialize session state for cross-tab updates
if 'data_updated' not in st.session_state:
    st.session_state.data_updated = False
if 'last_action' not in st.session_state:
    st.session_state.last_action = None
if 'action_count' not in st.session_state:
    st.session_state.action_count = 0

# Cache clinic and patient data to improve performance
@st.cache_data(ttl=300)  # Cache for 5 minutes
def get_cached_clinics():
    return DatabaseManager.get_all_clinics()

@st.cache_data(ttl=300)  # Cache for 5 minutes  
def get_cached_patients(clinic_id):
    return DatabaseManager.get_patients_by_clinic(clinic_id) if clinic_id else []

@st.cache_data(ttl=300)  # Cache for 5 minutes
def get_cached_patient_data(patient_id, clinic_id):
    return DatabaseManager.get_patient_by_id(patient_id, clinic_id)

@st.cache_data(ttl=300)  # Cache for 5 minutes
def get_cached_analytics_data(clinic_id):
    """Get analytics data for the selected clinic"""
    try:
        patients = DatabaseManager.get_patients_by_clinic(clinic_id)
        total_patients = len(patients)
        
        # Count patients with recent visits (last 30 days)
        recent_visits = 0
        total_alerts = 0
        
        for patient in patients:
            patient_id = patient.get('patient_id')
            if patient_id:
                alerts = DatabaseManager.get_alerts(patient_id, clinic_id) or []
                total_alerts += len(alerts)
                
                # Check for recent activity (simplified)
                notes = DatabaseManager.get_patient_notes(patient_id, clinic_id)
                if notes and len(notes.strip()) > 0:
                    recent_visits += 1
        
        return {
            'total_patients': total_patients,
            'recent_visits': recent_visits,
            'total_alerts': total_alerts,
            'active_rate': round((recent_visits / total_patients * 100) if total_patients > 0 else 0, 1)
        }
    except Exception as e:
        return {'total_patients': 0, 'recent_visits': 0, 'total_alerts': 0, 'active_rate': 0}

def clear_cache_on_update():
    """Clear relevant caches when data is updated"""
    get_cached_patients.clear()
    get_cached_patient_data.clear()
    get_cached_analytics_data.clear()
    st.session_state.data_updated = True

# -----------------------------
# Sidebar - Clinic and Patient Selection
# -----------------------------
st.sidebar.header("🏥 Select Clinic & Patient")
clinics = get_cached_clinics()
clinic_names = [c.get("clinic_name", c.get("clinic_id")) for c in clinics]
clinic_choice = st.sidebar.selectbox("Select Clinic", clinic_names, key="clinic_selectbox")

clinic_id: Optional[str] = None
for c in clinics:
    if c.get("clinic_name", c.get("clinic_id")) == clinic_choice:
        clinic_id = c.get("clinic_id")
        break

patients = get_cached_patients(clinic_id)
patient_names = [f"{p.get('first_name', '')} {p.get('last_name', '')}" for p in patients]
patient_choice = st.sidebar.selectbox("Select Patient", patient_names, key="patient_selectbox")

patient_id: Optional[str] = None
for p in patients:
    if f"{p.get('first_name', '')} {p.get('last_name', '')}" == patient_choice:
        patient_id = p.get("patient_id")
        break

# Store selections in session state for agent use
st.session_state.clinic_id = clinic_id
st.session_state.patient_id = patient_id
st.session_state.patient_choice = patient_choice

# Display current selections
if clinic_id and patient_id:
    # Show patient overview in sidebar with real data
    try:
        patient_data = get_cached_patient_data(patient_id, clinic_id)
        if patient_data:
            st.sidebar.markdown("### 👤 Patient Overview")
            # Get real data from patient record
            age = patient_data.get('age', patient_data.get('dob', 'N/A'))
            gender = patient_data.get('gender', 'N/A')
            first_name = patient_data.get('first_name', 'Unknown')
            last_name = patient_data.get('last_name', 'Patient')
            
            st.sidebar.markdown(f"**{first_name} {last_name}**")
            st.sidebar.markdown(f"**Age:** {age} | **Gender:** {gender}")
            
            # Notes section removed from sidebar as requested
    except Exception as e:
        st.sidebar.error(f"Error loading patient data: {e}")
else:
    st.sidebar.warning("⚠️ Please select a clinic and patient to continue")

# Show recent actions in sidebar
if st.session_state.action_count > 0:
    st.sidebar.markdown("### 🔄 Recent Activity")
    st.sidebar.info(f"Last action: {st.session_state.last_action}")
    st.sidebar.caption(f"Total actions: {st.session_state.action_count}")

# Create main layout with tabs
if patient_id and clinic_id:
    tab1, tab2, tab3, tab4, tab5 = st.tabs(["💬 AI Chat", "📊 Patient Data", "📄 Documents", "⚙️ Management", "📈 Analytics"])
    
    with tab1:
        # AI Chat Interface
        st.header("🤖 Healthcare AI Assistant")
        
        # Initialize chat history
        if "messages" not in st.session_state:
            st.session_state.messages = [
                {"role": "assistant", "content": f"Hello! I'm your healthcare AI assistant. I can help you with patient {patient_choice} at {clinic_choice}. How can I assist you today?"}
            ]
        
        # Initialize chat input
        if "main_chat_input" not in st.session_state:
            st.session_state["main_chat_input"] = ""

        # Sample prompts for quick actions
        st.subheader("🚀 Quick Actions")
        col1, col2, col3 = st.columns(3)
        
        with col1:
            if st.button("📋 Generate MC", key="mc_btn"):
                # Process immediately without forms
                agent = HealthcareAgent()
                try:
                    result = agent(
                        "Generate a medical certificate",
                        clinic_id=clinic_id,
                        patient_id=patient_id,
                        patient_name=patient_choice,
                        days_unfit=2,  # Default
                        diagnosis="Upper respiratory tract infection"  # Default
                    )
                    if isinstance(result, str) and "MEDICAL CERTIFICATE" in result:
                        st.success('✅ Medical Certificate generated!')
                        st.code(result, language="text")
                        combined_response = f"✅ Medical Certificate generated!\n\n```\n{result}\n```"
                        st.session_state.messages.append({"role": "assistant", "content": combined_response})
                        st.session_state.last_action = f"Generated MC for {patient_choice}"
                        st.session_state.action_count += 1
                        clear_cache_on_update()
                    else:
                        st.write(result)
                        st.session_state.messages.append({"role": "assistant", "content": str(result)})
                except Exception as e:
                    st.error(f"Error: {e}")
        
        with col2:
            if st.button("📨 Generate Referral", key="referral_btn"):
                # Process immediately without forms
                agent = HealthcareAgent()
                try:
                    result = agent(
                        "Generate a referral letter to cardiologist",
                        clinic_id=clinic_id,
                        patient_id=patient_id,
                        patient_name=patient_choice,
                        specialist="Cardiologist",  # Default
                        reason="Routine cardiac evaluation"  # Default
                    )
                    if isinstance(result, str) and "REFERRAL LETTER" in result:
                        st.success('✅ Referral Letter generated!')
                        st.code(result, language="text")
                        combined_response = f"✅ Referral Letter generated!\n\n```\n{result}\n```"
                        st.session_state.messages.append({"role": "assistant", "content": combined_response})
                        st.session_state.last_action = f"Generated referral for {patient_choice}"
                        st.session_state.action_count += 1
                        clear_cache_on_update()
                    else:
                        st.write(result)
                        st.session_state.messages.append({"role": "assistant", "content": str(result)})
                except Exception as e:
                    st.error(f"Error: {e}")
        
        with col3:
            if st.button("📊 Patient Summary", key="summary_btn"):
                st.session_state["main_chat_input"] = f"Provide a comprehensive summary of patient {patient_choice}"
                st.rerun()

        # Display chat messages
        for message in st.session_state.messages:
            with st.chat_message(message["role"]):
                st.markdown(message["content"])

        # Chat input
        chat_col1, chat_col2 = st.columns([5,1])
        with chat_col1:
            user_prompt = st.text_input("How can I help you today?", value=st.session_state["main_chat_input"], key="main_chat_input_box")
        with chat_col2:
            send_clicked = st.button("Send", key="send_chat_btn")

        if send_clicked and user_prompt and user_prompt.strip():
            # Clear the input immediately 
            st.session_state["main_chat_input"] = ""
            st.session_state.messages.append({"role": "user", "content": user_prompt})
            
            # Process the request
            agent = HealthcareAgent()
            try:
                response = agent(
                    user_prompt,
                    clinic_id=clinic_id,
                    patient_id=patient_id,
                    patient_name=patient_choice
                )
                
                # Check if response indicates data modification
                if isinstance(response, str):
                    response_lower = response.lower()
                    if any(keyword in response_lower for keyword in ['updated', 'added', 'created', 'generated', 'saved', 'modified']):
                        st.session_state.last_action = f"Chat: {user_prompt[:50]}..."
                        st.session_state.action_count += 1
                        clear_cache_on_update()
                
                # Handle the response
                if not handle_agent_response(response, user_prompt):
                    # Check if response is a medical certificate or referral letter template
                    if isinstance(response, str) and ("MEDICAL CERTIFICATE" in response or "REFERRAL LETTER" in response):
                        if "MEDICAL CERTIFICATE" in response:
                            success_msg = '✅ Medical Certificate generated!'
                        else:
                            success_msg = '✅ Referral Letter generated!'
                        # Store both success message and template in chat history
                        combined_response = f"{success_msg}\n\n```\n{response}\n```"
                        st.session_state.messages.append({"role": "assistant", "content": combined_response})
                        # Update session state to trigger cache refresh
                        st.session_state.last_action = f"Generated document for {patient_choice}"
                        st.session_state.action_count += 1
                        clear_cache_on_update()
                    else:
                        # Handle regular responses
                        st.write_stream(stream_response(str(response)))
                        st.session_state.messages.append({"role": "assistant", "content": str(response)})
            except Exception as e:
                error_msg = f"❌ Error: {str(e)}"
                st.error(error_msg)
                st.session_state.messages.append({"role": "assistant", "content": error_msg})
            
            st.rerun()
    
    with tab2:
        # Patient Data Tab
        st.header(f"📊 Patient Data - {patient_choice}")
        
        # Get fresh data or use cached data
        try:
            patient_data = get_cached_patient_data(patient_id, clinic_id)
            if patient_data:
                col1, col2 = st.columns(2)
                
                with col1:
                    st.subheader("📝 Clinical Notes")
                    notes = DatabaseManager.get_patient_notes(patient_id, clinic_id)
                    new_notes = st.text_area("Patient Notes", value=notes or "", height=150, key="notes_area")
                    if st.button("💾 Save Notes", key="save_notes_btn"):
                        DatabaseManager.set_patient_notes(patient_id, clinic_id, new_notes)
                        st.success("✅ Notes saved successfully!")
                        st.session_state.last_action = f"Updated notes for {patient_choice}"
                        st.session_state.action_count += 1
                        clear_cache_on_update()
                        st.rerun()
                
                with col2:
                    st.subheader("🩺 Recent Vitals")
                    vitals = DatabaseManager.get_recent_vitals(patient_id, clinic_id)
                    vitals_str = vitals if isinstance(vitals, str) else str(vitals) if vitals else ""
                    new_vitals = st.text_area("Vitals (BP, HR, Temp, etc.)", value=vitals_str, height=100, key="vitals_area")
                    if st.button("💾 Save Vitals", key="save_vitals_btn"):
                        # Convert string input to dict format for storage
                        vitals_dict = {"vitals_text": new_vitals} if new_vitals else {}
                        DatabaseManager.set_recent_vitals(patient_id, clinic_id, vitals_dict)
                        st.success("✅ Vitals saved successfully!")
                        st.session_state.last_action = f"Updated vitals for {patient_choice}"
                        st.session_state.action_count += 1
                        clear_cache_on_update()
                        st.rerun()
                
                # Demographics section
                st.subheader("👤 Demographics")
                demographics = DatabaseManager.get_demographics(patient_id, clinic_id)
                demo_col1, demo_col2, demo_col3 = st.columns(3)
                with demo_col1:
                    address = st.text_input("Address", value=demographics.get('address', '') if demographics else '', key="demo_address")
                with demo_col2:
                    phone = st.text_input("Phone", value=demographics.get('phone', '') if demographics else '', key="demo_phone")
                with demo_col3:
                    insurance = st.text_input("Insurance", value=demographics.get('insurance', '') if demographics else '', key="demo_insurance")
                
                if st.button("💾 Save Demographics", key="save_demo_btn"):
                    DatabaseManager.set_demographics(patient_id, clinic_id, address or "", phone or "", insurance or "")
                    st.success("✅ Demographics saved successfully!")
                    st.session_state.last_action = f"Updated demographics for {patient_choice}"
                    st.session_state.action_count += 1
                    clear_cache_on_update()
                    st.rerun()
                
                # Alerts section
                st.subheader("🚨 Patient Alerts")
                alerts = DatabaseManager.get_alerts(patient_id, clinic_id)
                if alerts:
                    for i, alert in enumerate(alerts):
                        alert_col1, alert_col2 = st.columns([4, 1])
                        with alert_col1:
                            st.warning(f"⚠️ {alert}")
                        with alert_col2:
                            if st.button("❌", key=f"remove_alert_{i}"):
                                current_alerts = DatabaseManager.get_alerts(patient_id, clinic_id)
                                current_alerts.remove(alert)
                                DatabaseManager.set_alerts(patient_id, clinic_id, current_alerts)
                                st.session_state.last_action = f"Removed alert for {patient_choice}"
                                st.session_state.action_count += 1
                                clear_cache_on_update()
                                st.rerun()
                
                new_alert = st.text_input("Add New Alert", key="new_alert_input")
                if st.button("➕ Add Alert", key="add_alert_btn"):
                    if new_alert.strip():
                        current_alerts = DatabaseManager.get_alerts(patient_id, clinic_id) or []
                        current_alerts.append(new_alert.strip())
                        DatabaseManager.set_alerts(patient_id, clinic_id, current_alerts)
                        st.success("✅ Alert added successfully!")
                        st.session_state.last_action = f"Added alert for {patient_choice}"
                        st.session_state.action_count += 1
                        clear_cache_on_update()
                        st.rerun()
        except Exception as e:
            st.error(f"Error loading patient data: {e}")
    
    with tab3:
        # Documents Tab
        st.header(f"📄 Documents - {patient_choice}")
        
        # Lab Results section
        st.subheader("🧪 Lab Results")
        lab_results = DatabaseManager.get_lab_results(patient_id, clinic_id)
        if lab_results:
            for i, result in enumerate(lab_results):
                result_col1, result_col2 = st.columns([4, 1])
                with result_col1:
                    # Format lab result properly
                    if isinstance(result, dict):
                        test_name = result.get('test', 'Unknown Test')
                        value = result.get('value', 'N/A')
                        unit = result.get('unit', '')
                        formatted_result = f"{test_name}: {value} {unit}".strip()
                        st.info(f"📊 {formatted_result}")
                    else:
                        st.info(f"📊 {result}")
                with result_col2:
                    if st.button("❌", key=f"remove_lab_{i}"):
                        current_labs = DatabaseManager.get_lab_results(patient_id, clinic_id)
                        current_labs.remove(result)
                        DatabaseManager.set_lab_results(patient_id, clinic_id, current_labs)
                        st.session_state.last_action = f"Removed lab result for {patient_choice}"
                        st.session_state.action_count += 1
                        clear_cache_on_update()
                        st.rerun()
        
        new_lab = st.text_input("Add Lab Result", key="new_lab_input")
        if st.button("➕ Add Lab Result", key="add_lab_btn"):
            if new_lab.strip():
                current_labs = DatabaseManager.get_lab_results(patient_id, clinic_id) or []
                current_labs.append(new_lab.strip())
                DatabaseManager.set_lab_results(patient_id, clinic_id, current_labs)
                st.success("✅ Lab result added successfully!")
                st.session_state.last_action = f"Added lab result for {patient_choice}"
                st.session_state.action_count += 1
                clear_cache_on_update()
                st.rerun()
        
        # File Upload section
        st.subheader("📁 Upload Documents")
        uploaded_file = st.file_uploader("Choose a file", type=['pdf', 'doc', 'docx', 'txt', 'jpg', 'png'])
        if uploaded_file and st.button("📤 Upload", key="upload_btn"):
            try:
                file_name = uploaded_file.name
                s3_key = f"patients/{patient_id}/documents/{file_name}"
                upload_result = upload_to_s3(uploaded_file.getvalue(), s3_key)
                if upload_result:
                    DatabaseManager.add_document_to_patient(patient_id, clinic_id, file_name, s3_key)
                    st.success(f"✅ File '{file_name}' uploaded successfully!")
                    st.session_state.last_action = f"Uploaded document for {patient_choice}"
                    st.session_state.action_count += 1
                    clear_cache_on_update()
                    st.rerun()
                else:
                    st.error("❌ Upload failed")
            except Exception as e:
                st.error(f"❌ Upload error: {e}")
    
    with tab4:
        # Management Tab
        st.header(f"⚙️ Patient Management - {patient_choice}")
        
        # Tasks section
        st.subheader("📋 Tasks & Reminders")
        tasks = DatabaseManager.get_tasks(patient_id, clinic_id)
        if tasks:
            for i, task in enumerate(tasks):
                task_col1, task_col2 = st.columns([4, 1])
                with task_col1:
                    # Format task properly
                    if isinstance(task, dict):
                        task_text = task.get('task', 'Unknown Task')
                        done = task.get('done', False)
                        status = "✅" if done else "📝"
                        st.info(f"{status} {task_text}")
                    else:
                        st.info(f"📝 {task}")
                with task_col2:
                    if st.button("❌", key=f"remove_task_{i}"):
                        current_tasks = DatabaseManager.get_tasks(patient_id, clinic_id)
                        current_tasks.remove(task)
                        DatabaseManager.set_tasks(patient_id, clinic_id, current_tasks)
                        st.session_state.last_action = f"Completed task for {patient_choice}"
                        st.session_state.action_count += 1
                        clear_cache_on_update()
                        st.rerun()
        
        new_task = st.text_input("Add New Task", key="new_task_input")
        if st.button("➕ Add Task", key="add_task_btn"):
            if new_task.strip():
                current_tasks = DatabaseManager.get_tasks(patient_id, clinic_id) or []
                current_tasks.append(new_task.strip())
                DatabaseManager.set_tasks(patient_id, clinic_id, current_tasks)
                st.success("✅ Task added successfully!")
                st.session_state.last_action = f"Added task for {patient_choice}"
                st.session_state.action_count += 1
                clear_cache_on_update()
                st.rerun()
    
    with tab5:
        # Analytics Tab - Now with live data updates
        st.header(f"📈 Analytics - {clinic_choice}")
        
        # Get fresh analytics data
        analytics_data = get_cached_analytics_data(clinic_id)
        
        # Display metrics
        metric_col1, metric_col2, metric_col3, metric_col4 = st.columns(4)
        
        with metric_col1:
            st.metric("👥 Total Patients", analytics_data['total_patients'])
        
        with metric_col2:
            st.metric("🏥 Recent Activity", analytics_data['recent_visits'])
        
        with metric_col3:
            st.metric("🚨 Active Alerts", analytics_data['total_alerts'])
        
        with metric_col4:
            st.metric("📊 Activity Rate", f"{analytics_data['active_rate']}%")
        
        # Show activity feed
        st.subheader("🔄 Recent Activity Feed")
        if st.session_state.action_count > 0:
            st.success(f"Latest: {st.session_state.last_action}")
            st.info(f"Total actions today: {st.session_state.action_count}")
            
            # Auto-refresh analytics when data is updated
            if st.session_state.data_updated:
                st.info("📊 Analytics data refreshed due to recent changes")
                st.session_state.data_updated = False
        else:
            st.info("No recent activity recorded")
        
        # Refresh button
        if st.button("🔄 Refresh Analytics", key="refresh_analytics_btn"):
            get_cached_analytics_data.clear()
            st.success("Analytics refreshed!")
            st.rerun()

else:
    # No patient/clinic selected
    st.info("👈 Please select a clinic and patient from the sidebar to get started.")
    
    # Show available clinics and patients
    if clinics:
        st.subheader("🏥 Available Clinics")
        for clinic in clinics:
            clinic_name = clinic.get("clinic_name", clinic.get("clinic_id"))
            st.write(f"• {clinic_name}")
