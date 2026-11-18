# 🧠 AI Resume Parser + Scorer

**Live demo:** https://kalif-resume-parser.streamlit.app

Upload a resume, paste a job description, and see how well they match in seconds. It also tells you which keywords from the job post your resume is missing.

Built for job seekers who want to beat ATS filters and recruiters who want a fast first read.

## What it does

- Reads **PDF, DOCX and TXT** resumes
- Pulls out **name, email and phone**
- Detects **skills** from a list you control (whole word match, so "Git" won't match "GitHub")
- Estimates **years of experience**
- Gives a **match score** against a job post
- Lists the **job keywords your resume is missing**
- Exports everything as a **JSON report**

## Stack

`Python` `Streamlit` `spaCy` `scikit-learn` `pypdf` `python-docx`

## Run it

```bash
pip install -r requirements.txt
streamlit run app.py
```

The spaCy English model installs with the requirements. If it's missing, the app downloads it on first run.

## How the score works

- **60% keyword coverage:** the share of meaningful job post terms that appear in the resume
- **40% similarity:** TF-IDF cosine similarity between the resume and the job post

Coverage gets more weight because that is what ATS filters and recruiters check first.

## Project layout

```
app.py            Streamlit UI
parser_core.py    Parsing and scoring logic
tests/            Unit tests (run with: python -m pytest)
```

---

Built by **Kalif Abu** · [LinkedIn](https://linkedin.com/in/kalif-abu-262430264)
