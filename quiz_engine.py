"""Creates a 5-question MCQ test from the job's skills and grades it."""
import json
import random

from parser import find_skills
from rag_assistant import ask_ollama

# skill: (question, correct answer, three wrong answers)
BANK = {
    "python": ("Which Python type is immutable?", "tuple", "list", "dict", "set"),
    "sql": ("Which clause filters groups after GROUP BY?", "HAVING", "WHERE", "ORDER BY", "LIMIT"),
    "rest api": ("Which HTTP status means a resource was created?", "201", "200", "404", "500"),
    "git": ("Which command creates and switches to a new branch?", "git switch -c name", "git push name", "git merge name", "git init name"),
    "docker": ("What is a Docker image?", "A read-only template for containers", "A running process", "A virtual disk backup", "A screenshot"),
    "django": ("What does Django's ORM do?", "Maps classes to database tables", "Styles pages", "Compiles Python", "Hosts DNS"),
    "react": ("Which hook stores component state?", "useState", "useRoute", "useStyle", "useHTML"),
    "javascript": ("What does === check?", "Value and type", "Value only", "Type only", "Assignment"),
    "html": ("Which tag creates a hyperlink?", "<a>", "<link>", "<href>", "<nav>"),
    "css": ("Which layout system is one-dimensional?", "Flexbox", "Grid", "Float table", "Z-index"),
    "machine learning": ("What is overfitting?", "Good on training data, poor on new data", "Poor on all data", "Too little training time", "Too few features only"),
    "deep learning": ("What does backpropagation compute?", "Gradients of the loss", "Input data", "Test labels", "File sizes"),
    "nlp": ("What is a text embedding?", "A vector representing meaning", "A font file", "A zip of text", "A spell checker"),
    "pandas": ("Which method removes missing values?", "dropna()", "remove_null()", "clean()", "popna()"),
    "linux": ("Which command lists files?", "ls", "cd", "pwd", "rm"),
}


def make_question(q, correct, *wrong):
    options = [correct, *wrong]
    random.Random(q).shuffle(options)  # same order on every run
    return {"q": q, "options": options, "answer": correct}


def rule_based(jd):
    skills = [s for s in find_skills(jd) if s in BANK]
    skills += [s for s in BANK if s not in skills]  # pad to 5 with general questions
    return [make_question(*BANK[s]) for s in skills[:5]]


def valid(quiz):
    return len(quiz) == 5 and all(
        isinstance(x.get("q"), str) and isinstance(x.get("options"), list)
        and len(x["options"]) == 4 and all(isinstance(o, str) for o in x["options"])
        and len(set(x["options"])) == 4 and x.get("answer") in x["options"] for x in quiz)


def generate(jd, llm="llama3.2", use_llm=True):
    if use_llm:
        reply = ask_ollama(
            "Write 5 multiple-choice screening questions for this job. Return JSON only: "
            '{"questions":[{"q":"...","options":["a","b","c","d"],"answer":"exact text of correct option"}]}'
            f"\n\nJOB:\n{jd}", llm, json_mode=True)
        try:
            quiz = json.loads(reply)["questions"]
            if valid(quiz):
                return {"source": "Ollama", "questions": quiz}
        except (TypeError, KeyError, ValueError, AttributeError):
            pass
    return {"source": "built-in question bank", "questions": rule_based(jd)}


def grade(questions, answers):
    return sum(a == q["answer"] for q, a in zip(questions, answers))
