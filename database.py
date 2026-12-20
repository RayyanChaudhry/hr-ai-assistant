"""SQLite storage. Every function opens, uses and closes its own connection."""
import json
import sqlite3

DB = "hr_assistant.db"


def run(sql, args=()):
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    try:
        with con:  # commits automatically
            cur = con.execute(sql, args)
            return [dict(r) for r in cur.fetchall()] if cur.description else cur.lastrowid
    finally:
        con.close()


def init():
    run("CREATE TABLE IF NOT EXISTS jobs(id INTEGER PRIMARY KEY, title TEXT, jd TEXT, quiz TEXT)")
    run("""CREATE TABLE IF NOT EXISTS candidates(id INTEGER PRIMARY KEY, job_id INT, filename TEXT,
        name TEXT, email TEXT, phone TEXT, text TEXT, details TEXT, score REAL,
        shortlisted INT DEFAULT 0, UNIQUE(job_id, filename))""")
    run("CREATE TABLE IF NOT EXISTS chats(id INTEGER PRIMARY KEY, job_id INT, question TEXT, answer TEXT)")
    run("""CREATE TABLE IF NOT EXISTS quiz_results(id INTEGER PRIMARY KEY, candidate_id INT,
        score INT, total INT, answers TEXT, taken_at TEXT DEFAULT CURRENT_TIMESTAMP)""")


def add_job(title, jd):
    return run("INSERT INTO jobs(title, jd) VALUES(?,?)", (title, jd))


def jobs():
    return run("SELECT * FROM jobs ORDER BY id DESC")


def save_candidate(job_id, filename, info, text, result):
    run("""INSERT INTO candidates(job_id, filename, name, email, phone, text, details, score)
        VALUES(?,?,?,?,?,?,?,?) ON CONFLICT(job_id, filename) DO UPDATE SET name=excluded.name,
        email=excluded.email, phone=excluded.phone, text=excluded.text,
        details=excluded.details, score=excluded.score""",
        (job_id, filename, info["name"], info["email"], info["phone"], text,
         json.dumps(result), result["final"]))


def ranked(job_id):
    rows = run("SELECT * FROM candidates WHERE job_id=? ORDER BY score DESC, name", (job_id,))
    for i, r in enumerate(rows, 1):
        r["rank"] = i
        r["details"] = json.loads(r["details"])
    return rows


def set_shortlist(job_id, ids):
    run("UPDATE candidates SET shortlisted=0 WHERE job_id=?", (job_id,))
    for cid in ids:
        run("UPDATE candidates SET shortlisted=1 WHERE id=?", (cid,))


def save_quiz(job_id, quiz):
    run("UPDATE jobs SET quiz=? WHERE id=?", (json.dumps(quiz), job_id))


def save_chat(job_id, q, a):
    run("INSERT INTO chats(job_id, question, answer) VALUES(?,?,?)", (job_id, q, a))


def chats(job_id):
    return run("SELECT * FROM chats WHERE job_id=? ORDER BY id", (job_id,))


def save_result(candidate_id, score, total, answers):
    run("INSERT INTO quiz_results(candidate_id, score, total, answers) VALUES(?,?,?,?)",
        (candidate_id, score, total, json.dumps(answers)))


def results(job_id):
    return run("""SELECT c.name, c.filename, r.score, r.total, r.taken_at FROM quiz_results r
        JOIN candidates c ON c.id=r.candidate_id WHERE c.job_id=? ORDER BY r.id DESC""", (job_id,))
