from parser_core import analyze_resume, match_job

RESUME = """Jane Doe
jane.doe@example.com | (905) 555-1234
Security analyst with 4 years of experience in fraud detection.
Skills: Python, SQL, GitHub, Splunk, AWS
"""

JOB = "We need a security analyst with Python, SQL, Splunk and incident response experience."


def test_analyze_resume():
    result = analyze_resume(RESUME, ["Python", "SQL", "Git", "AWS", "Excel"])
    assert result["name"] == "Jane Doe"
    assert result["email"] == "jane.doe@example.com"
    assert result["phone"] == "(905) 555-1234"
    assert result["experience"] == "4+ years"
    # "Git" must not match "GitHub"
    assert result["skills"] == ["AWS", "Python", "SQL"]


def test_match_job():
    match = match_job(RESUME, JOB)
    assert 0 < match["score"] <= 100
    assert any("incident" in k for k in match["missing_keywords"])
