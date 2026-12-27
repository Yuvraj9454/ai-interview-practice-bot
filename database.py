import os
import hmac
import hashlib
import sqlite3
from datetime import datetime

DB_FILE = "interviews.db"


def get_connection():
    return sqlite3.connect(DB_FILE)


def init_db():
    conn = get_connection()
    conn.execute(
        """CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            salt TEXT,
            password_hash TEXT
        )"""
    )
    conn.execute(
        """CREATE TABLE IF NOT EXISTS interviews (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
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


def hash_password(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 100000).hex()


def create_user(username, password):
    salt = os.urandom(16)
    password_hash = hash_password(password, salt)
    conn = get_connection()
    try:
        cursor = conn.execute(
            "INSERT INTO users (username, salt, password_hash) VALUES (?, ?, ?)",
            (username, salt.hex(), password_hash),
        )
        conn.commit()
        return cursor.lastrowid
    except sqlite3.IntegrityError:
        return None
    finally:
        conn.close()


def verify_user(username, password):
    conn = get_connection()
    row = conn.execute(
        "SELECT id, salt, password_hash FROM users WHERE username = ?", (username,)
    ).fetchone()
    conn.close()
    if row is None:
        return None
    user_id, salt_hex, stored_hash = row
    check = hash_password(password, bytes.fromhex(salt_hex))
    if hmac.compare_digest(check, stored_hash):
        return user_id
    return None


def save_interview(user_id, role, difficulty, average_score, summary, history):
    conn = get_connection()
    cursor = conn.cursor()
    date = datetime.now().strftime("%d %b %Y %H:%M")
    cursor.execute(
        "INSERT INTO interviews (user_id, date, role, difficulty, average_score, summary) VALUES (?, ?, ?, ?, ?, ?)",
        (user_id, date, role, difficulty, average_score, summary),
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


def get_all_interviews(user_id):
    conn = get_connection()
    rows = conn.execute(
        "SELECT id, date, role, difficulty, average_score FROM interviews WHERE user_id = ? ORDER BY id",
        (user_id,),
    ).fetchall()
    conn.close()
    return rows