# AI Resume Screening & Shortlisting Assistant

## Setup (Windows PowerShell, Python 3.10 to 3.12)
```powershell
cd hr-ai-assistant
py -3.11 -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python generate_sample_data.py
streamlit run app.py
```
If activation is blocked: `Set-ExecutionPolicy -Scope Process RemoteSigned`.

**Internet is needed once**, for installation and the first download of `all-MiniLM-L6-v2` (about 90 MB).
After that the app runs offline.

**Optional Ollama:** install it from ollama.com, then run `ollama pull llama3.2`.

## Demo
1. Create a job and upload `sample_data/jobs/backend_developer.txt`.
2. Upload every file in `sample_data/resumes` and click **Screen resumes**.
3. Review the ranking, save a shortlist, ask "Who knows Docker?", then generate and take the quiz.

## Pipeline (for your presentation)
1. **Parse** (`parser.py`): pdfplumber or python-docx extracts text. Regular expressions find email,
   phone, headings and skills from a fixed list.
2. **Embed** (`scorer.py`): MiniLM turns text into 384-number vectors. Long text is split into
   overlapping chunks and their vectors are averaged.
3. **Score**: `0.5 × semantic + 0.3 × skill match + 0.2 × ATS`, each out of 100.
   - Semantic: cosine similarity between resume and job vectors.
   - Skill match: required skills found ÷ required skills.
   - ATS: 100 minus penalties for missing contact details or headings, odd length or garbled text.
4. **Store** (`database.py`): jobs, candidates, scores, shortlists, chats and quiz results go into SQLite.
5. **RAG chat** (`rag_assistant.py`): find the 5 resume chunks closest to the question among the Top 10,
   then give them to Ollama. Without Ollama, fixed rules answer from the stored data.
6. **Quiz** (`quiz_engine.py`): Ollama writes 5 questions, or a built-in bank is used. Grading is exact matching.

## Limitations to mention
- The score is a screening aid. A human should make the hiring decision.
- Names stay visible to HR, so reviewers should watch for name-based bias.
- "Django or FastAPI" counts as two required skills. Skills outside the list are not detected.
- ATS rules are simple heuristics, and scanned-image PDFs are not supported (no OCR).
- The fallback question bank is small and technical, so it does not suit non-technical jobs.
- The quiz is taken on the HR computer and is not a secure exam.
