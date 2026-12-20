import json

import pandas as pd
import streamlit as st
from sentence_transformers import SentenceTransformer

import database as db
import parser as cv
import quiz_engine
import rag_assistant
from scorer import explain, score_resume

st.set_page_config(page_title="AI Resume Screening Assistant", layout="wide")


@st.cache_resource(show_spinner="Loading embedding model...")
def load_model():
    return SentenceTransformer("all-MiniLM-L6-v2")


db.init()
st.title("AI Resume Screening Assistant")

with st.sidebar:
    st.header("Settings")
    use_llm = st.toggle("Use Ollama if running", value=True)
    llm = st.selectbox("Ollama model", ["llama3.2", "mistral"])
    jobs = {f"{j['title']} (#{j['id']})": j for j in db.jobs()}
    picked = st.selectbox("Saved job", list(jobs)) if jobs else None
    job = jobs.get(picked)

screen, shortlist, chat, quiz = st.tabs(["Screening", "Shortlist & Explainability", "HR Chat", "Screening Quiz"])
ranked = db.ranked(job["id"]) if job else []
top10 = ranked[:10]

with screen:
    with st.expander("Create a new job", expanded=not job):
        title = st.text_input("Job title")
        jd_file = st.file_uploader("Upload job description (.txt), or paste below", type=["txt"])
        pasted = st.text_area("Job description")
        if st.button("Save job"):
            jd = jd_file.getvalue().decode("utf-8", "ignore") if jd_file else pasted
            if title.strip() and jd.strip():
                db.add_job(title.strip(), jd)
                st.rerun()
            st.warning("Enter a title and a description.")
    if job:
        st.write("**Required skills detected:**", ", ".join(cv.find_skills(job["jd"])) or "none (skill score will be 0)")
        files = st.file_uploader("Upload resumes", type=["pdf", "docx"], accept_multiple_files=True)
        if st.button("Screen resumes", type="primary", disabled=not files):
            model, failed, bar = load_model(), [], st.progress(0.0)
            for i, f in enumerate(files, 1):
                try:
                    text = cv.extract_text(f, f.name)
                    if not text:
                        raise ValueError("no readable text (scanned image?)")
                    info = cv.contact_info(text, f.name)
                    db.save_candidate(job["id"], f.name, info, text, score_resume(model, text, job["jd"], info))
                except Exception as e:  # one bad file must not stop the batch
                    failed.append(f"{f.name}: {e}")
                bar.progress(i / len(files))
            st.session_state["failed"] = failed
            st.rerun()
        for message in st.session_state.pop("failed", []):
            st.error(message)
    if ranked:
        st.dataframe(pd.DataFrame([{
            "Rank": c["rank"], "Name": c["name"], "Score": c["score"],
            "Semantic": c["details"]["semantic"], "Skills": c["details"]["skills"],
            "ATS": c["details"]["ats"], "Email": c["email"], "File": c["filename"]} for c in ranked]),
            hide_index=True, use_container_width=True)

if not ranked:
    for tab in (shortlist, chat, quiz):
        tab.info("Create a job and screen some resumes first.")
    st.stop()

labels = {c["id"]: f"#{c['rank']} {c['name']}" for c in ranked}
by_id = {c["id"]: c for c in ranked}

with shortlist:
    chosen = st.multiselect("Shortlisted candidates", list(labels), format_func=labels.get,
                            default=[c["id"] for c in ranked if c["shortlisted"]], key=f"short{job['id']}")
    if st.button("Save shortlist"):
        db.set_shortlist(job["id"], chosen)
        st.success("Saved: " + (", ".join(by_id[i]["name"] for i in chosen) or "empty shortlist"))
    if chosen:
        table = pd.DataFrame([{k: by_id[i][k] for k in ("rank", "name", "email", "phone", "score")} for i in chosen])
        st.download_button("Download shortlist CSV", table.to_csv(index=False), "shortlist.csv")
    st.subheader("Why this rank?")
    cid = st.selectbox("Candidate", list(labels), format_func=labels.get)
    st.markdown(explain(by_id[cid]))
    with st.expander("Extracted resume text"):
        st.text(by_id[cid]["text"])

with chat:
    st.caption("Answers use the Top 10 candidates. Each question is answered on its own.")
    question = st.chat_input("e.g. Who knows Docker?")
    if question:
        with st.spinner("Thinking..."):
            reply = rag_assistant.answer(load_model(), question, top10, llm, use_llm)
        db.save_chat(job["id"], question, reply)
    for m in db.chats(job["id"]):
        st.chat_message("user").write(m["question"])
        st.chat_message("assistant").markdown(m["answer"])

with quiz:
    if st.button("Generate new 5-question test" if job["quiz"] else "Generate 5-question test"):
        with st.spinner("Writing questions..."):
            db.save_quiz(job["id"], quiz_engine.generate(job["jd"], llm, use_llm))
        st.rerun()
    if job["quiz"]:
        test = json.loads(job["quiz"])
        st.caption(f"Source: {test['source']}. Review AI-written questions before using them.")
        who = st.selectbox("Candidate taking the test (Top 10)", [c["id"] for c in top10], format_func=labels.get)
        with st.form(f"quiz-{job['id']}-{who}", clear_on_submit=True):
            answers = [st.radio(f"{n}. {q['q']}", q["options"], index=None, key=f"{who}-{n}-{q['q']}")
                       for n, q in enumerate(test["questions"], 1)]
            if st.form_submit_button("Submit and grade"):
                if None in answers:
                    st.warning("Answer all questions, then submit again.")
                else:
                    score = quiz_engine.grade(test["questions"], answers)
                    db.save_result(who, score, len(answers), answers)
                    st.success(f"{by_id[who]['name']} scored {score}/{len(answers)}")
    done = db.results(job["id"])
    if done:
        st.dataframe(pd.DataFrame(done), hide_index=True, use_container_width=True)
