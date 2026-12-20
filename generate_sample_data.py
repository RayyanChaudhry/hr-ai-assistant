"""Creates 18 sample resumes (.docx) and 2 job descriptions in sample_data/. All people are fictional."""
from pathlib import Path

import docx

ROLES = {
    "Backend Developer": ("Python, Django, FastAPI, SQL, PostgreSQL, REST API, Git, Docker, Linux, AWS",
                          "Built REST API services and optimised database queries"),
    "AI/ML Intern": ("Python, Machine Learning, Deep Learning, NLP, PyTorch, scikit-learn, Pandas, NumPy, Git",
                     "Trained and evaluated text classification models"),
    "Frontend Developer": ("JavaScript, TypeScript, React, HTML, CSS, Git, REST API, Figma",
                           "Built responsive web interfaces with reusable components"),
    "Graphic Designer": ("Photoshop, Illustrator, Figma", "Designed posters, logos and brand kits"),
    "Accountant": ("Accounting, Excel, QuickBooks", "Prepared ledgers, tax filings and monthly reports"),
}
PEOPLE = {
    "Backend Developer": ["Ali Raza", "Sara Khan", "Daniel Smith", "Hina Malik", "Omar Farooq"],
    "AI/ML Intern": ["Ayesha Noor", "Bilal Ahmed", "Priya Sharma", "Hamza Sheikh", "Maria Lopez"],
    "Frontend Developer": ["Usman Tariq", "Emily Chen", "Zainab Iqbal", "Ahmed Nawaz"],
    "Graphic Designer": ["Noor Fatima", "Lucas Brown"],
    "Accountant": ["Imran Qureshi", "Grace Wilson"],
}


def main():
    out = Path("sample_data")
    (out / "resumes").mkdir(parents=True, exist_ok=True)
    (out / "jobs").mkdir(exist_ok=True)
    number = 0
    for role, names in PEOPLE.items():
        skills, work = ROLES[role]
        for i, name in enumerate(names):
            number += 1
            all_skills = skills.split(", ")
            keep = all_skills[:max(3, len(all_skills) - i * 2)]  # later people have fewer skills
            doc = docx.Document()
            doc.add_heading(name, 0)
            doc.add_paragraph(f"{name.lower().replace(' ', '.')}@example.com | +92 300 00000{number:02d}")
            sections = [("Summary", f"{role} who enjoys teamwork and learning new tools."),
                        ("Skills", ", ".join(keep)),
                        ("Experience", f"{role}, Sample Company ({2025 - len(names) + i} - 2026). {work}. "
                                       f"Used {keep[0]} and {keep[1]} daily and worked with a small team."),
                        ("Projects", f"Personal project using {keep[-1]} with documentation and testing."),
                        ("Education", "Bachelor's degree, Sample University")]
            for heading, body in sections:
                if heading == "Education" and i == 3:
                    continue  # deliberately imperfect, to show the ATS check
                doc.add_heading(heading, 1)
                doc.add_paragraph(body)
            doc.save(out / "resumes" / f"{name.replace(' ', '_')}.docx")
    (out / "jobs" / "backend_developer.txt").write_text(
        "Backend Developer. We need someone to build REST API services in Python with Django or "
        "FastAPI, SQL and PostgreSQL, using Git and Docker.", encoding="utf-8")
    (out / "jobs" / "ai_ml_intern.txt").write_text(
        "AI/ML Intern. Work on NLP and machine learning models using Python, PyTorch, "
        "scikit-learn, Pandas and Git.", encoding="utf-8")
    print(f"Created {number} resumes and 2 job descriptions in {out.resolve()}")


if __name__ == "__main__":
    main()
