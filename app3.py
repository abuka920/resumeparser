import streamlit as st
import PyPDF2
import docx
import re
import spacy
import json
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# Load SpaCy model
nlp = spacy.load("en_core_web_sm")

# === Resume Reading Functions ===
def extract_pdf_text(file):
    reader = PyPDF2.PdfReader(file)
    text = ""
    for page in reader.pages:
        text += page.extract_text() or ""
    return text.strip()

def extract_docx_text(file):
    doc = docx.Document(file)
    return "\n".join([para.text for para in doc.paragraphs]).strip()

def extract_txt_text(file):
    return file.read().decode('utf-8').strip()

# === Info Extractors ===
def extract_contact_info(text):
    email = re.findall(r'\S+@\S+', text)
    phone = re.findall(r'\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}', text)
    return {
        "Email": email[0] if email else "Not found",
        "Phone": phone[0] if phone else "Not found"
    }

def extract_name(text):
    doc = nlp(text)
    for ent in doc.ents:
        if ent.label_ == "PERSON":
            return ent.text
    return "Not found"

def extract_skills(text, known_skills):
    found = []
    lower_text = text.lower()
    for skill in known_skills:
        if skill.lower() in lower_text:
            found.append(skill)
    return list(set(found))

def estimate_years_experience(text):
    patterns = [
        r"(\d+)\+?\s+years",
        r"experience\s+of\s+(\d+)\s+years",
        r"(\d+)\s+years\s+experience"
    ]
    for pattern in patterns:
        match = re.search(pattern, text.lower())
        if match:
            return f"{match.group(1)}+ years"
    return "Not specified"

def calculate_similarity(text1, text2):
    tfidf = TfidfVectorizer(stop_words='english')
    tfidf_matrix = tfidf.fit_transform([text1, text2])
    return round(cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0] * 100, 2)

# === Streamlit UI ===
st.set_page_config(page_title="Top-Tier Resume Parser", layout="wide")
st.title("🧠 AI Resume Parser + Scorer")
st.write("Upload a resume and compare it against a job description to get a match score.")

col1, col2 = st.columns(2)

with col1:
    uploaded_file = st.file_uploader("Upload Resume (PDF, DOCX, or TXT)", type=["pdf", "docx", "txt"])

with col2:
    job_desc = st.text_area("Paste Job Description Here")

# Custom skill input
default_skills = "Python, SQL, AWS, Machine Learning, Data Analysis, Linux, Cybersecurity, Power BI, Excel, Git"
custom_skills_input = st.text_area("Enter Skill Keywords (comma-separated)", value=default_skills)
skill_list = [skill.strip() for skill in custom_skills_input.split(",") if skill.strip()]

if uploaded_file:
    file_type = uploaded_file.name.split(".")[-1].lower()

    if file_type == "pdf":
        resume_text = extract_pdf_text(uploaded_file)
    elif file_type == "docx":
        resume_text = extract_docx_text(uploaded_file)
    elif file_type == "txt":
        resume_text = extract_txt_text(uploaded_file)
    else:
        st.error("Unsupported file format.")
        resume_text = ""

    if resume_text:
        st.subheader("🔍 Resume Analysis")

        name = extract_name(resume_text)
        contact = extract_contact_info(resume_text)
        experience = estimate_years_experience(resume_text)
        skills = extract_skills(resume_text, skill_list)

        st.markdown(f"**Name:** {name}")
        st.markdown(f"**Email:** {contact['Email']}")
        st.markdown(f"**Phone:** {contact['Phone']}")
        st.markdown(f"**Experience:** {experience}")
        st.markdown("**Skills Detected:**")
        st.write(skills)

        if job_desc:
            st.subheader("📊 Job Matching Score")
            score = calculate_similarity(resume_text, job_desc)
            st.write(f"**Match Score:** {score}%")

            if score > 75:
                st.success("✅ Excellent Match!")
            elif score > 50:
                st.warning("⚠️ Partial Match")
            else:
                st.error("❌ Weak Match")

            # Downloadable JSON report
            report_data = {
                "Name": name,
                "Email": contact['Email'],
                "Phone": contact['Phone'],
                "Experience": experience,
                "Skills Detected": skills,
                "Match Score (%)": score
            }

            json_report = json.dumps(report_data, indent=2)
            st.download_button("📥 Download Report (JSON)", json_report, file_name="resume_match_report.json")
