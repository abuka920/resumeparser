"""AI Resume Parser + Scorer.

Upload a resume, paste a job description, get a match score and a list of
keywords the resume is missing.

Run with:  streamlit run app.py
"""

import json
import re

import streamlit as st

from parser_core import (
    analyze_resume,
    extract_docx_text,
    extract_pdf_text,
    extract_txt_text,
    match_job,
)

DEFAULT_SKILLS = (
    "Python, SQL, AWS, Azure, Machine Learning, Data Analysis, Linux, "
    "Cybersecurity, Power BI, Excel, Git, Salesforce, Tableau, Java, JavaScript"
)

st.set_page_config(page_title="AI Resume Parser + Scorer", page_icon="🧠", layout="wide")
st.title("🧠 AI Resume Parser + Scorer")
st.write("Upload a resume and compare it against a job description to get a match score.")

col1, col2 = st.columns(2)
with col1:
    uploaded_file = st.file_uploader(
        "Upload resume (PDF, DOCX or TXT)", type=["pdf", "docx", "txt"]
    )
with col2:
    job_desc = st.text_area("Paste the job description here", height=200)

custom_skills_input = st.text_area("Skill keywords (comma separated)", value=DEFAULT_SKILLS)
skill_list = [s.strip() for s in custom_skills_input.split(",") if s.strip()]

if uploaded_file:
    file_type = uploaded_file.name.rsplit(".", 1)[-1].lower()
    readers = {"pdf": extract_pdf_text, "docx": extract_docx_text, "txt": extract_txt_text}

    try:
        resume_text = readers[file_type](uploaded_file)
    except Exception as exc:  # bad or corrupted file
        st.error(f"Could not read that file: {exc}")
        st.stop()

    if not resume_text:
        st.error("No text found in that file. Scanned PDFs need OCR first.")
        st.stop()

    result = analyze_resume(resume_text, skill_list)

    st.subheader("🔍 Resume Analysis")
    a, b, c, d = st.columns(4)
    a.metric("Name", result["name"])
    b.metric("Email", result["email"])
    c.metric("Phone", result["phone"])
    d.metric("Experience", result["experience"])

    st.markdown("**Skills detected**")
    if result["skills"]:
        st.write(" · ".join(result["skills"]))
    else:
        st.write("None of the listed skills were found.")

    report = dict(result)

    if job_desc.strip():
        match = match_job(resume_text, job_desc)
        score = match["score"]

        st.subheader("📊 Job Match")
        st.progress(min(int(score), 100), text=f"Match score: {score}%")

        if score >= 60:
            st.success("✅ Strong match")
        elif score >= 35:
            st.warning("⚠️ Partial match")
        else:
            st.error("❌ Weak match")

        if match["missing_keywords"]:
            st.markdown("**Keywords in the job post that your resume is missing**")
            st.write(", ".join(match["missing_keywords"]))

        report.update(match)

    name_slug = re.sub(r"[^a-z0-9]+", "_", result["name"].lower()).strip("_") or "resume"
    st.download_button(
        "📥 Download report (JSON)",
        json.dumps(report, indent=2),
        file_name=f"{name_slug}_report.json",
        mime="application/json",
    )
