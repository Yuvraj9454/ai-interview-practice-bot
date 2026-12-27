import os
import re
import streamlit as st
from dotenv import load_dotenv
from google import genai

load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
MODEL = "gemini-3.5-flash-lite"
TOTAL_QUESTIONS = 5


def ask_ai(prompt):
    response = client.models.generate_content(model=MODEL, contents=prompt)
    return response.text


def get_question(role, difficulty, asked):
    previous = "\n".join(asked) if asked else "None"
    prompt = (
        f"Ask me one {difficulty} interview question for a {role} position. "
        "The candidate is a college fresher. "
        f"Do not repeat or closely resemble these earlier questions:\n{previous}\n"
        "Give only the question."
    )
    return ask_ai(prompt)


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


if "stage" not in st.session_state:
    st.session_state.stage = "setup"
    st.session_state.history = []
    st.session_state.current_q = ""

st.title("AI Interview Practice Bot")
stage = st.session_state.stage
history = st.session_state.history

if stage == "setup":
    role = st.selectbox("Choose a role", ["Python Developer", "Data Analyst", "HR Round"])
    difficulty = st.selectbox("Difficulty", ["Easy", "Medium", "Hard"])
    if st.button("Start interview"):
        st.session_state.role = role
        st.session_state.difficulty = difficulty
        st.session_state.history = []
        st.session_state.pop("summary", None)
        with st.spinner("Preparing your first question..."):
            st.session_state.current_q = get_question(role, difficulty, [])
        st.session_state.stage = "answering"
        st.rerun()

elif stage == "answering":
    n = len(history) + 1
    st.progress((n - 1) / TOTAL_QUESTIONS)
    st.subheader(f"Question {n} of {TOTAL_QUESTIONS}")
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
            })
            st.session_state.stage = "feedback"
            st.rerun()

elif stage == "feedback":
    last = history[-1]
    st.progress(len(history) / TOTAL_QUESTIONS)
    st.subheader(f"Question {len(history)} of {TOTAL_QUESTIONS}")
    st.info(last["question"])
    st.write("**Your answer:**", last["answer"])
    st.metric("Score", f"{last['score']}/10")
    st.write(last["feedback"])
    if len(history) < TOTAL_QUESTIONS:
        if st.button("Next question"):
            asked = [h["question"] for h in history]
            with st.spinner("Preparing the next question..."):
                st.session_state.current_q = get_question(
                    st.session_state.role, st.session_state.difficulty, asked
                )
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

    for i, item in enumerate(history, 1):
        with st.expander(f"Question {i}: {item['score']}/10"):
            st.write("**Question:**", item["question"])
            st.write("**Your answer:**", item["answer"])
            st.write(item["feedback"])

    if st.button("Start new interview"):
        st.session_state.stage = "setup"
        st.session_state.history = []
        st.session_state.pop("summary", None)
        st.rerun()