import streamlit as st
import time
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
    # Handle any other agent dict response (user-friendly message)
    elif isinstance(response, dict):
        # Show the message in a nice info box, and list required fields if present
        msg = response.get('message') or str(response)
        st.info(msg)
        if 'fields' in response and isinstance(response['fields'], list):
            st.markdown('**Required fields:** ' + ', '.join(response['fields']))
        return True
    return False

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

# Initialize chat history in session state
if "messages" not in st.session_state:
    st.session_state.messages = []

# Display chat messages from history on app rerun
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# --- Sample Prompts and Chat Input (AFTER patient/clinic selection, before main chat logic) ---
sample_prompts = [
    "Generate a medical certificate for this patient.",
    "Write a referral letter to cardiology.",
    "Summarize this patient’s last visit.",
    "List all allergies and chronic conditions.",
    "What are the key risks for this patient?",
    "Schedule a follow-up appointment for next week.",
    "Upload a new lab result for this patient.",
    "Show me the patient’s medication history.",
    "Draft a discharge summary.",
    "Send a message to the primary doctor."
]
if "main_chat_input" not in st.session_state:
    st.session_state["main_chat_input"] = ""
with st.expander("💡 Sample Prompts (click to use)"):
    for prompt in sample_prompts:
        if st.button(prompt, key=f"sample_{prompt}"):
            st.session_state["main_chat_input"] = prompt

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
        if not patient_id or not clinic_id:
            st.warning("Please select a clinic and a patient from the sidebar first.")
        else:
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

# --- Example: Patient Notes display and edit ---
if patient_id and clinic_id:
    st.subheader("Patient Notes")
    notes = DatabaseManager.get_patient_notes(patient_id, clinic_id)
    st.text_area("Notes", value=notes, height=80, key="notes_display", disabled=True)
    with st.form(key="notes_form"):
        new_notes = st.text_area("Edit/Add Notes", value=notes, height=80)
        submitted = st.form_submit_button("Save Notes")
        if submitted:
            DatabaseManager.set_patient_notes(patient_id, clinic_id, new_notes)
            st.success("Notes updated!")
            st.rerun()

# --- Example: Recent Vitals display and edit ---
if patient_id and clinic_id:
    st.subheader("Recent Vitals")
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
        submitted = st.form_submit_button("Save Vitals")
        if submitted:
            new_vitals = {"BP": bp, "HR": hr, "Temp": temp}
            DatabaseManager.set_recent_vitals(patient_id, clinic_id, new_vitals)
            st.success("Vitals updated!")
            st.rerun()

# --- Patient Documents ---
st.header("📄 Patient Documents")
if patient_id and clinic_id:
    st.subheader("Upload New Document")
    uploaded_file = st.file_uploader("Choose a file", type=None, key="doc_upload")
    if uploaded_file is not None:
        # Save to S3
        file_bytes = uploaded_file.read()
        file_name = uploaded_file.name
        s3_key = f"{clinic_id}/{patient_id}/{file_name}"
        try:
            upload_to_s3(file_bytes, s3_key)
            # Update patient record in DB
            DatabaseManager.add_document_to_patient(patient_id, clinic_id, file_name, s3_key)
            st.success(f"Uploaded {file_name}!")
            st.rerun()
        except Exception as e:
            st.error(f"Upload failed: {e}")
    st.subheader("Existing Documents")
    files = list_files_in_s3(prefix=f"{clinic_id}/{patient_id}/")
    if files:
        for file_key in files:
            url = generate_presigned_url(file_key)
            st.markdown(f"- [{file_key.split('/')[-1]}]({url})")
    else:
        st.info("No documents found.")
else:
    st.sidebar.warning("Select a patient to see documents.")