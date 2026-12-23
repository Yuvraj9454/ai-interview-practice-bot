import os
import streamlit as st
from dotenv import load_dotenv
from google import genai

load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
MODEL = "gemini-3.5-flash-lite"


def ask_ai(prompt):
    response = client.models.generate_content(model=MODEL, contents=prompt)
    return response.text


st.title("AI Interview Practice Bot")

role = st.selectbox("Choose a role", ["Python Developer", "Data Analyst", "HR Round"])
difficulty = st.selectbox("Difficulty", ["Easy", "Medium", "Hard"])

if st.button("Get question"):
    prompt = (
        f"Ask me one {difficulty} interview question for a {role} position. "
        "The candidate is a college fresher. Give only the question."
    )
    st.session_state.question = ask_ai(prompt)
    st.session_state.feedback = ""

if "question" in st.session_state:
    st.info(st.session_state.question)
    answer = st.text_area("Your answer", height=150)

    if st.button("Submit answer"):
        if answer.strip() == "":
            st.warning("Please type your answer first.")
        else:
            eval_prompt = f"""You are a strict but kind interviewer for a {role} position.
Question: {st.session_state.question}
Candidate's answer: {answer}

Reply in this format:
Score: X/10
What was good: ...
What was missing: ...
Better sample answer: ..."""
            with st.spinner("Checking your answer..."):
                st.session_state.feedback = ask_ai(eval_prompt)

if st.session_state.get("feedback"):
    st.subheader("Feedback")
    st.write(st.session_state.feedback)