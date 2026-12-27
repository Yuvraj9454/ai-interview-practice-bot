import os
import re
import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from google import genai
from pypdf import PdfReader

from database import init_db, create_user, verify_user, save_interview, get_all_interviews

load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
MODEL = "gemini-3.5-flash-lite"
TOTAL_QUESTIONS = 5
FOLLOWUP_BELOW = 7

init_db()


def ask_ai(prompt):
    response = client.models.generate_content(model=MODEL, contents=prompt)
    return response.text


def get_question(role, difficulty, asked, resume_text="", last=None):
    if last is not None and last["score"] < FOLLOWUP_BELOW and not last["is_followup"]:
        prompt = f"""You are interviewing a college fresher for a {role} position.
Previous question: {last['question']}
Candidate's answer: {last['answer']}
The answer was weak or incomplete. Ask ONE short follow-up question that
checks the part they missed. Give only the question."""
        return ask_ai(prompt), True

    previous = "\n".join(asked) if asked else "None"
    resume_part = ""
    if resume_text:
        resume_part = (
            "Base the question on the skills, projects or experience in this resume:\n"
            f"{resume_text[:3000]}\n"
        )
    prompt = (
        f"Ask me one {difficulty} interview question for a {role} position. "
        "The candidate is a college fresher. "
        f"Do not repeat or closely resemble these earlier questions:\n{previous}\n"
        f"{resume_part}"
        "Give only the question."
    )
    return ask_ai(prompt), False


def evaluate(role, question, answer):
    prompt = f"""You are a strict but kind interviewer for a {role} position.
Question: {question}
Candidate's answer: {answer}

Reply in exactly this format:
Score: X/10
What was good: ...
What was missing: ...
Better sample answer: ..."""
    return ask_ai(prompt)


def extract_score(text):
    match = re.search(r"Score:\s*(\d+(?:\.\d+)?)\s*/\s*10", text)
    if match:
        return float(match.group(1))
    return 0.0


def read_resume(uploaded_file):
    reader = PdfReader(uploaded_file)
    return "\n".join((page.extract_text() or "") for page in reader.pages)


def make_summary(role, history):
    details = ""
    for i, item in enumerate(history, 1):
        details += f"Q{i}: {item['question']}\nAnswer: {item['answer']}\nScore: {item['score']}/10\n\n"
    prompt = f"""You are an interview coach. Here is a {role} mock interview:

{details}
Write a short final report with these headings:
Strengths:
Weak areas:
3 tips to improve:"""
    return ask_ai(prompt)


def show_progress():
    rows = get_all_interviews(st.session_state.user_id)
    if not rows:
        return
    st.divider()
    st.subheader("Your progress")
    df = pd.DataFrame(rows, columns=["ID", "Date", "Role", "Difficulty", "Average score"])
    col1, col2 = st.columns(2)
    col1.metric("Interviews taken", len(df))
    col2.metric("Best average score", f"{df['Average score'].max():.1f}/10")
    st.line_chart(df.set_index("Date")["Average score"])
    st.dataframe(df.drop(columns=["ID"]), use_container_width=True, hide_index=True)


st.title("AI Interview Practice Bot")

if "user_id" not in st.session_state:
    login_tab, signup_tab = st.tabs(["Login", "Sign up"])

    with login_tab:
        login_user = st.text_input("Username", key="login_user")
        login_pass = st.text_input("Password", type="password", key="login_pass")
        if st.button("Login"):
            user_id = verify_user(login_user.strip(), login_pass)
            if user_id is None:
                st.error("Wrong username or password.")
            else:
                st.session_state.user_id = user_id
                st.session_state.username = login_user.strip()
                st.rerun()

    with signup_tab:
        new_user = st.text_input("Choose a username", key="new_user")
        new_pass = st.text_input("Choose a password", type="password", key="new_pass")
        if st.button("Create account"):
            if len(new_user.strip()) < 3:
                st.warning("Username must be at least 3 characters.")
            elif len(new_pass) < 6:
                st.warning("Password must be at least 6 characters.")
            else:
                user_id = create_user(new_user.strip(), new_pass)
                if user_id is None:
                    st.error("That username is already taken.")
                else:
                    st.session_state.user_id = user_id
                    st.session_state.username = new_user.strip()
                    st.rerun()
    st.stop()

if "stage" not in st.session_state:
    st.session_state.stage = "setup"
    st.session_state.history = []
    st.session_state.current_q = ""
    st.session_state.is_followup = False
    st.session_state.resume_text = ""
    st.session_state.saved = False

with st.sidebar:
    st.write(f"Logged in as **{st.session_state.username}**")
    if st.button("Logout"):
        for key in list(st.session_state.keys()):
            del st.session_state[key]
        st.rerun()

stage = st.session_state.stage
history = st.session_state.history

if stage == "setup":
    role = st.selectbox("Choose a role", ["Python Developer", "Data Analyst", "HR Round"])
    difficulty = st.selectbox("Difficulty", ["Easy", "Medium", "Hard"])
    uploaded = st.file_uploader("Upload your resume (optional, PDF)", type="pdf")
    if st.button("Start interview"):
        resume_text = ""
        if uploaded is not None:
            resume_text = read_resume(uploaded)
            if resume_text.strip() == "":
                st.warning("Could not read text from this PDF. Continuing without a resume.")
        st.session_state.resume_text = resume_text
        st.session_state.role = role
        st.session_state.difficulty = difficulty
        st.session_state.history = []
        st.session_state.saved = False
        st.session_state.pop("summary", None)
        with st.spinner("Preparing your first question..."):
            question, is_followup = get_question(role, difficulty, [], resume_text)
        st.session_state.current_q = question
        st.session_state.is_followup = is_followup
        st.session_state.stage = "answering"
        st.rerun()
    show_progress()

elif stage == "answering":
    n = len(history) + 1
    st.progress((n - 1) / TOTAL_QUESTIONS)
    st.subheader(f"Question {n} of {TOTAL_QUESTIONS}")
    if st.session_state.is_followup:
        st.caption("Follow-up based on your previous answer")
    st.info(st.session_state.current_q)
    answer = st.text_area("Your answer", height=150, key=f"answer_{n}")
    if st.button("Submit answer"):
        if answer.strip() == "":
            st.warning("Please type your answer first.")
        else:
            with st.spinner("Checking your answer..."):
                feedback = evaluate(st.session_state.role, st.session_state.current_q, answer)
            history.append({
                "question": st.session_state.current_q,
                "answer": answer,
                "score": extract_score(feedback),
                "feedback": feedback,
                "is_followup": st.session_state.is_followup,
            })
            st.session_state.stage = "feedback"
            st.rerun()

elif stage == "feedback":
    last = history[-1]
    st.progress(len(history) / TOTAL_QUESTIONS)
    st.subheader(f"Question {len(history)} of {TOTAL_QUESTIONS}")
    if last["is_followup"]:
        st.caption("Follow-up question")
    st.info(last["question"])
    st.write("**Your answer:**", last["answer"])
    st.metric("Score", f"{last['score']}/10")
    st.write(last["feedback"])
    if len(history) < TOTAL_QUESTIONS:
        if st.button("Next question"):
            asked = [h["question"] for h in history]
            with st.spinner("Preparing the next question..."):
                question, is_followup = get_question(
                    st.session_state.role,
                    st.session_state.difficulty,
                    asked,
                    st.session_state.resume_text,
                    last,
                )
            st.session_state.current_q = question
            st.session_state.is_followup = is_followup
            st.session_state.stage = "answering"
            st.rerun()
    else:
        if st.button("Finish and see report"):
            st.session_state.stage = "report"
            st.rerun()

elif stage == "report":
    st.subheader("Final report")
    average = sum(h["score"] for h in history) / len(history)
    col1, col2 = st.columns(2)
    col1.metric("Average score", f"{average:.1f}/10")
    col2.metric("Questions answered", len(history))

    if "summary" not in st.session_state:
        with st.spinner("Writing your report..."):
            st.session_state.summary = make_summary(st.session_state.role, history)
    st.write(st.session_state.summary)

    if not st.session_state.saved:
        save_interview(
            st.session_state.user_id,
            st.session_state.role,
            st.session_state.difficulty,
            average,
            st.session_state.summary,
            history,
        )
        st.session_state.saved = True
        st.success("Interview saved to your history.")

    for i, item in enumerate(history, 1):
        tag = " (follow-up)" if item["is_followup"] else ""
        with st.expander(f"Question {i}{tag}: {item['score']}/10"):
            st.write("**Question:**", item["question"])
            st.write("**Your answer:**", item["answer"])
            st.write(item["feedback"])

    if st.button("Start new interview"):
        st.session_state.stage = "setup"
        st.session_state.history = []
        st.session_state.saved = False
        st.session_state.pop("summary", None)
        st.rerun()