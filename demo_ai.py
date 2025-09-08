# demo_ai.py

import streamlit as st
from src.aws_services import generate_ai_summary

st.set_page_config(
    page_title="AI Summary Demo",
    page_icon="🤖",
    layout="centered"
)

st.title("🤖 AWS AI Summary Demo")
st.markdown("""
Enter patient notes or any text, and the AWS Bedrock AI model will generate a concise medical summary.
""")

# Input text area
input_text = st.text_area("Patient Notes / Input Text", height=200)

# Optional override for model ID
model_id = st.text_input("Bedrock Model ID (leave blank to use default from .env)", "")

if st.button("Generate AI Summary"):
    if not input_text.strip():
        st.warning("Please enter some text to summarize.")
    else:
        with st.spinner("Generating summary with AWS AI..."):
            summary = generate_ai_summary(input_text, model_id if model_id.strip() else None)
            st.success("✅ AI Summary Generated!")
            st.write(summary)
