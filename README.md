# AI Interview Practice Bot

A web app that simulates a job interview. It asks role-based questions,
scores your answers out of 10 with feedback, asks follow-up questions when
an answer is weak, and gives a final performance report.

## Features
- Role and difficulty selection
- Resume upload for personalized questions
- AI scoring and feedback for each answer
- Follow-up questions on weak answers
- Login with per-user interview history and progress chart

## Tech stack
Python, Streamlit, Gemini API, SQLite, pypdf, pandas

## Run locally
1. pip install -r requirements.txt
2. Create a .env file with GEMINI_API_KEY=your_key
3. streamlit run app.py