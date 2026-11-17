"""Resume parsing and scoring logic, kept separate from the UI so it can be tested."""

import re
from functools import lru_cache

import docx
from pypdf import PdfReader
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PHONE_RE = re.compile(r"(?:\+?1[\s.-]?)?\(?\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4}")
YEARS_RE = re.compile(
    r"(\d{1,2})\+?\s*(?:years?|yrs?)(?:\s+of)?(?:\s+\w+){0,3}?\s+experience"
    r"|experience\s+(?:of\s+)?(\d{1,2})\+?\s*(?:years?|yrs?)",
    re.IGNORECASE,
)


@lru_cache(maxsize=1)
def get_nlp():
    """Load the spaCy model once. Download it if it is missing."""
    import spacy

    try:
        return spacy.load("en_core_web_sm")
    except OSError:
        from spacy.cli import download

        download("en_core_web_sm")
        return spacy.load("en_core_web_sm")


# ---------- File readers ----------

def extract_pdf_text(file):
    reader = PdfReader(file)
    return "\n".join(page.extract_text() or "" for page in reader.pages).strip()


def extract_docx_text(file):
    document = docx.Document(file)
    return "\n".join(p.text for p in document.paragraphs).strip()


def extract_txt_text(file):
    return file.read().decode("utf-8", errors="ignore").strip()


# ---------- Extractors ----------

def extract_contact_info(text):
    email = EMAIL_RE.search(text)
    phone = PHONE_RE.search(text)
    return {
        "email": email.group(0) if email else "Not found",
        "phone": phone.group(0).strip() if phone else "Not found",
    }


def extract_name(text):
    """Names are almost always at the top, so only look there."""
    top = text[:400]
    for ent in get_nlp()(top).ents:
        if ent.label_ == "PERSON" and len(ent.text.split()) >= 2:
            return ent.text.strip()
    # Fallback: first short line made of letters only
    for line in top.splitlines():
        line = line.strip()
        if 1 < len(line.split()) <= 4 and re.fullmatch(r"[A-Za-z .'-]+", line):
            return line
    return "Not found"


def extract_skills(text, known_skills):
    """Whole word match so 'Git' does not match 'GitHub' and 'R' does not match everything."""
    found = []
    for skill in known_skills:
        pattern = r"(?<![A-Za-z0-9])" + re.escape(skill) + r"(?![A-Za-z0-9])"
        if re.search(pattern, text, re.IGNORECASE):
            found.append(skill)
    return sorted(set(found), key=str.lower)


def estimate_years_experience(text):
    years = [int(a or b) for a, b in YEARS_RE.findall(text)]
    years = [y for y in years if 0 < y < 50]
    return f"{max(years)}+ years" if years else "Not specified"


def analyze_resume(text, known_skills):
    contact = extract_contact_info(text)
    return {
        "name": extract_name(text),
        "email": contact["email"],
        "phone": contact["phone"],
        "experience": estimate_years_experience(text),
        "skills": extract_skills(text, known_skills),
    }


# ---------- Job matching ----------

GENERIC_JOB_WORDS = {
    "experience", "years", "year", "work", "working", "team", "ability", "strong",
    "skills", "role", "candidate", "looking", "need", "required", "preferred",
    "including", "knowledge", "plus", "join", "responsibilities", "requirements",
}


def match_job(resume_text, job_text, top_n=10):
    """Score = 40% TF-IDF similarity + 60% share of job keywords found in the resume.

    Pure cosine similarity runs low even for good matches because resumes are
    much longer than job posts. Keyword coverage is what recruiters and ATS
    filters actually check, so it carries more weight.
    """
    vectorizer = TfidfVectorizer(
        stop_words="english", token_pattern=r"(?u)\b[a-zA-Z][a-zA-Z+#.]{1,}\b"
    )
    matrix = vectorizer.fit_transform([resume_text, job_text])
    similarity = float(cosine_similarity(matrix[0:1], matrix[1:2])[0][0])

    terms = vectorizer.get_feature_names_out()
    resume_vec = matrix[0].toarray()[0]
    job_vec = matrix[1].toarray()[0]
    job_terms = [i for i in range(len(terms)) if job_vec[i] > 0 and terms[i] not in GENERIC_JOB_WORDS]

    if not job_terms:
        return {"score": round(similarity * 100, 1), "missing_keywords": []}

    covered = sum(1 for i in job_terms if resume_vec[i] > 0)
    coverage = covered / len(job_terms)
    score = round((0.4 * similarity + 0.6 * coverage) * 100, 1)

    missing = sorted(
        ((job_vec[i], terms[i]) for i in job_terms if resume_vec[i] == 0), reverse=True
    )
    return {"score": score, "missing_keywords": [t for _, t in missing[:top_n]]}
