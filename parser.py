"""Turns a PDF/DOCX resume into text, contact details, skills and an ATS readability score."""
import re
from pathlib import Path

import docx
import pdfplumber

SKILLS = ["python", "java", "javascript", "typescript", "react", "html", "css", "sql", "django",
          "flask", "fastapi", "node.js", "rest api", "git", "docker", "aws", "postgresql", "mongodb",
          "machine learning", "deep learning", "nlp", "pytorch", "tensorflow", "scikit-learn",
          "pandas", "numpy", "figma", "photoshop", "illustrator", "excel", "accounting",
          "quickbooks", "linux"]
SECTIONS = {"summary": r"summary|profile|objective", "skills": r"skills",
            "experience": r"experience|employment|work history",
            "education": r"education", "projects": r"projects"}


def extract_text(file, filename):
    if filename.lower().endswith(".pdf"):
        with pdfplumber.open(file) as pdf:
            return "\n".join(page.extract_text() or "" for page in pdf.pages).strip()
    doc = docx.Document(file)
    lines = [p.text for p in doc.paragraphs]
    for table in doc.tables:
        for row in table.rows:
            lines.append(" ".join(cell.text for cell in row.cells))
    return "\n".join(lines).strip()


def find_skills(text):
    low = text.lower()
    return [s for s in SKILLS
            if re.search(rf"(?<![a-z0-9]){re.escape(s)}(?![a-z0-9+#])", low)]


def contact_info(text, filename):
    email = re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", text)
    phone = re.search(r"\+?\d[\d ()-]{8,}\d", text)
    name = Path(filename).stem.replace("_", " ").replace("-", " ").title()  # fallback
    for line in text.splitlines()[:5]:
        line = line.strip()
        words = line.split()
        heading = line.lower() in ("curriculum vitae", "resume")
        if 2 <= len(words) <= 4 and not heading and all(w.replace(".", "").replace("-", "").isalpha() for w in words):
            name = line
            break
    return {"name": name, "email": email.group() if email else "",
            "phone": phone.group() if phone else ""}


def ats_check(text, info):
    """Start at 100 and subtract points for things that trip up applicant tracking systems."""
    score, issues = 100, []
    checks = [(info["email"], 20, "No email found"), (info["phone"], 10, "No phone number found")]
    for section in ("skills", "experience", "education"):
        found = re.search(rf"(?im)^\s*(?:\w+ )?(?:{SECTIONS[section]})\s*:?\s*$", text)
        checks.append((found, 15, f"No clear '{section.title()}' heading"))
    words = len(text.split())
    checks.append((80 <= words <= 1200, 15, f"Unusual length ({words} words)"))
    checks.append((text.count("\ufffd") + text.count("(cid:") == 0, 10, "Unreadable characters"))
    for passed, penalty, message in checks:
        if not passed:
            score -= penalty
            issues.append(message)
    return max(score, 0), issues
