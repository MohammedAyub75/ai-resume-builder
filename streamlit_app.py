import streamlit as st
import requests
import json
import logging
from typing import Optional

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# API base URL (adjust if your FastAPI runs on a different host/port)
API_BASE_URL = "http://localhost:8000"


# Helper function to clean up text (add spaces where needed)
def clean_text(text: str) -> str:
    """Add spaces to concatenated text (e.g., 'ComputerScience' -> 'Computer Science')"""
    if not text:
        return text
    # Add space before capital letters (except first) and numbers
    result = text[0]
    for char in text[1:]:
        if char.isupper() or char.isdigit():
            result += " " + char
        else:
            result += char
    return result


# Helper function to call the API for generating resume from text
def generate_from_text(resume_text: str, job_text: Optional[str]) -> dict:
    try:
        payload = {
            "resume_input": resume_text,
            "job_input": job_text if job_text else "",
        }
        logger.info(f"Sending text-based resume generation request: {payload}")
        response = requests.post(
            f"{API_BASE_URL}/generate-cv-enhanced", json=payload, timeout=3000
        )
        response.raise_for_status()
        logger.info("Text-based resume generation successful")
        return response.json()
    except requests.RequestException as e:
        logger.error(f"Error generating resume from text: {str(e)}")
        st.error(f"Failed to generate resume: {str(e)}")
        return {}


# Helper function to call the API for generating resume from files
def generate_from_files(resume_file, job_file: Optional[bytes]) -> dict:
    try:
        files = {
            "resume_file": (resume_file.name, resume_file.read(), resume_file.type)
        }
        if job_file:
            files["job_file"] = (job_file.name, job_file.read(), job_file.type)
        logger.info(
            f"Sending file-based resume generation request for {resume_file.name}"
        )
        response = requests.post(
            f"{API_BASE_URL}/upload-generate-cv-enhanced", files=files, timeout=3000
        )
        response.raise_for_status()
        logger.info("File-based resume generation successful")
        return response.json()
    except requests.RequestException as e:
        logger.error(f"Error generating resume from files: {str(e)}")
        st.error(f"Failed to generate resume from files: {str(e)}")
        return {}


# Helper function to update resume with instructions
def update_resume(
    current_resume: dict, instructions: str, job_description: Optional[str]
) -> dict:
    try:
        data = {
            "current_resume": json.dumps(current_resume),
            "instructions": instructions,
            "job_description": job_description if job_description else "",
        }
        logger.info(f"Sending resume update request with resume: {str(current_resume)}")
        logger.info(f"Sending resume update request with instructions: {instructions}")
        logger.info(
            f"Sending resume update request with job information: {str(job_description)}"
        )
        response = requests.post(
            f"{API_BASE_URL}/update-resume-enhanced", data=data, timeout=3000
        )
        response.raise_for_status()
        logger.info("Resume update successful")
        return response.json()
    except requests.RequestException as e:
        logger.error(f"Error updating resume: {str(e)}")
        st.error(f"Failed to update resume: {str(e)}")
        return {}


# Helper function to download resume
def download_resume(resume_data: dict, output_format: str) -> bytes:
    try:
        data = {
            "resume_data_str": json.dumps(resume_data),
            "output_format": output_format,
        }
        logger.info(f"Sending download request for {output_format}")
        response = requests.post(
            f"{API_BASE_URL}/download-resume", data=data, timeout=30
        )
        response.raise_for_status()
        logger.info("Resume download successful")
        return response.content
    except requests.RequestException as e:
        logger.error(f"Error downloading resume: {str(e)}")
        st.error(f"Failed to download resume: {str(e)}")
        return b""


# Function to format resume data for display
def format_resume_data(resume_data: dict) -> str:
    if not isinstance(resume_data, dict):
        resume_data = {}

    formatted = f"**Name:** {clean_text(resume_data.get('name', 'N/A'))}\n\n"

    contact = resume_data.get("contact") or {}
    formatted += "**Contact:**\n"
    formatted += f"- Phone: {contact.get('phone', 'N/A')}\n"
    formatted += f"- Email: {contact.get('email', 'N/A')}\n"
    formatted += f"- Location: {contact.get('location', 'N/A')}\n"
    formatted += f"- LinkedIn: {contact.get('linkedin', 'N/A')}\n\n"

    formatted += f"**Profile Summary:** {resume_data.get('profile_summary', 'N/A')}\n\n"

    formatted += "**Education:**\n"
    for edu in resume_data.get("education") or []:
        degree = clean_text(edu.get("degree", "N/A"))
        institution = clean_text(edu.get("institution", "N/A"))
        year = edu.get("year", "N/A")
        gpa = edu.get("gpa", "N/A")
        formatted += f"- {degree} from {institution}, {year} (GPA: {gpa})\n"
    formatted += "\n"

    formatted += "**Experience:**\n"
    for exp in resume_data.get("experience") or []:
        title = clean_text(exp.get("title", "N/A"))
        company = clean_text(exp.get("company", "N/A"))
        duration = exp.get("duration", "N/A")
        location = exp.get("location", "N/A")
        description = exp.get("description", "N/A")
        formatted += f"- {title} at {company} ({duration}), {location}\n"
        formatted += f"  Description: {description}\n"
    formatted += "\n"

    skills = resume_data.get("skills") or []
    formatted += f"**Skills:** {', '.join(skills) if skills else 'N/A'}\n\n"

    formatted += "**Achievements:**\n"
    for ach in resume_data.get("achievements") or []:
        formatted += f"- {ach}\n"
    formatted += "\n"

    formatted += "**Projects:**\n"
    for proj in resume_data.get("projects") or []:
        name = clean_text(proj.get("name", "N/A"))
        description = proj.get("description", "N/A")
        technologies = proj.get("technologies") or []
        formatted += f"- {name}: {description}\n"
        formatted += f"  Technologies: {', '.join(technologies)}\n"

    return formatted


# Function to format ATS feedback
def format_ats_feedback(ats_feedback: dict) -> str:
    formatted = f"**ATS Score:** {ats_feedback.get('score', 'N/A')}\n\n"
    missing_keywords = ats_feedback.get("missing_keywords", [])
    formatted += f"**Missing Keywords:** {', '.join(missing_keywords) if missing_keywords else 'None'}\n\n"
    formatted += "**Suggested Improvements:**\n"
    for imp in ats_feedback.get("suggested_improvements", []):
        formatted += f"- {imp}\n"
    formatted += "\n"
    keyword_matches = ats_feedback.get("keyword_matches", {})
    formatted += f"**Keyword Matches:** {json.dumps(keyword_matches, indent=2) if keyword_matches else 'None'}\n\n"
    formatted += f"**Overall Feedback:** {ats_feedback.get('overall_feedback', 'N/A')}"
    return formatted


# Streamlit app
st.title("Resume Generator and Editor")

# Sidebar for initial input
with st.sidebar:
    st.header("Input Options")
    input_type = st.radio("Choose input method:", ("Upload Files", "Paste Text"))

    if input_type == "Upload Files":
        resume_file = st.file_uploader("Upload Resume (PDF/DOCX)", type=["pdf", "docx"])
        job_file = st.file_uploader(
            "Upload Job Description (PDF/DOCX, optional)", type=["pdf", "docx"]
        )
        if st.button("Generate Resume"):
            if resume_file:
                logger.info(f"Processing uploaded resume file: {resume_file.name}")
                result = generate_from_files(resume_file, job_file)
                if result:
                    st.session_state.current_resume = result.get("resume_data")
                    st.session_state.job_description = result.get("job_description", "")
                    st.session_state.messages = []  # Reset chat
                    st.session_state.messages.append(
                        {
                            "role": "assistant",
                            "content": "Generated Resume:\n"
                            + format_resume_data(result.get("resume_data", {})),
                        }
                    )
                    if "ats_feedback" in result:
                        st.session_state.messages.append(
                            {
                                "role": "assistant",
                                "content": "ATS Feedback:\n"
                                + format_ats_feedback(result["ats_feedback"]),
                            }
                        )
            else:
                st.error("Please upload a resume file.")

    else:  # Paste Text
        resume_text = st.text_area("Paste Resume Text")
        job_text = st.text_area("Paste Job Description Text (optional)")
        if st.button("Generate Resume"):
            if resume_text:
                logger.info("Processing text-based resume input")
                result = generate_from_text(resume_text, job_text)
                if result:
                    st.session_state.current_resume = result.get("resume_data")
                    # Store job description from API response
                    st.session_state.job_description = result.get("job_description", "")
                    st.session_state.messages = []
                    st.session_state.messages.append(
                        {
                            "role": "assistant",
                            "content": "Generated Resume:\n"
                            + format_resume_data(result.get("resume_data", {})),
                        }
                    )
                    if "ats_feedback" in result:
                        st.session_state.messages.append(
                            {
                                "role": "assistant",
                                "content": "ATS Feedback:\n"
                                + format_ats_feedback(result["ats_feedback"]),
                            }
                        )
            else:
                st.error("Please provide resume text.")

# Chat interface for displaying and editing
if "messages" not in st.session_state:
    st.session_state.messages = []
if "current_resume" not in st.session_state:
    st.session_state.current_resume = None
if "job_description" not in st.session_state:
    st.session_state.job_description = ""

st.header("Resume Chat")
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# Chat input for editing instructions
instructions = st.chat_input(
    "Enter instructions to edit the resume (e.g., 'Add Docker to skills')"
)
if instructions and st.session_state.current_resume:
    # Append user instructions to messages
    st.session_state.messages.append({"role": "user", "content": instructions})
    with st.chat_message("user"):
        st.markdown(instructions)

    # Update resume
    result = update_resume(
        st.session_state.current_resume, instructions, st.session_state.job_description
    )
    if result:
        # Update session state with new resume data
        st.session_state.current_resume = result.get("resume_data")
        # Append updated resume to messages
        st.session_state.messages.append(
            {
                "role": "assistant",
                "content": "Updated Resume:\n"
                + format_resume_data(result.get("resume_data", {})),
            }
        )
        if "ats_feedback" in result:
            st.session_state.messages.append(
                {
                    "role": "assistant",
                    "content": "Updated ATS Feedback:\n"
                    + format_ats_feedback(result["ats_feedback"]),
                }
            )
        # Force UI refresh to display updated messages
        st.rerun()

# Download section
if st.session_state.current_resume:
    st.header("Download Resume")
    output_format = st.selectbox("Choose format:", ["docx", "pdf"])
    if st.button("Download"):
        file_content = download_resume(
            {"resume_data": st.session_state.current_resume}, output_format
        )
        if file_content:
            st.download_button(
                label=f"Download resume.{output_format}",
                data=file_content,
                file_name=f"resume_{st.session_state.current_resume.get('name', 'resume').replace(' ', '_')}.{output_format}",
                mime=(
                    "application/octet-stream"
                    if output_format == "pdf"
                    else "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                ),
            )
