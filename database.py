import sqlite3
from datetime import datetime

DB_FILE = "interviews.db"


def get_connection():
    return sqlite3.connect(DB_FILE)


def init_db():
    conn = get_connection()
    conn.execute(
        """CREATE TABLE IF NOT EXISTS interviews (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT,
            role TEXT,
            difficulty TEXT,
            average_score REAL,
            summary TEXT
        )"""
    )
    conn.execute(
        """CREATE TABLE IF NOT EXISTS answers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            interview_id INTEGER,
            question TEXT,
            answer TEXT,
            score REAL,
            feedback TEXT
        )"""
    )
    conn.commit()
    conn.close()


def save_interview(role, difficulty, average_score, summary, history):
    conn = get_connection()
    cursor = conn.cursor()
    date = datetime.now().strftime("%d %b %Y %H:%M")
    cursor.execute(
        "INSERT INTO interviews (date, role, difficulty, average_score, summary) VALUES (?, ?, ?, ?, ?)",
        (date, role, difficulty, average_score, summary),
    )
    interview_id = cursor.lastrowid
    for item in history:
        cursor.execute(
            "INSERT INTO answers (interview_id, question, answer, score, feedback) VALUES (?, ?, ?, ?, ?)",
            (interview_id, item["question"], item["answer"], item["score"], item["feedback"]),
        )
    conn.commit()
    conn.close()
    return interview_id


def get_all_interviews():
    conn = get_connection()
    rows = conn.execute(
        "SELECT id, date, role, difficulty, average_score FROM interviews ORDER BY id"
    ).fetchall()
    conn.close()
    return rows