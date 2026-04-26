"""SQLite database for storing conversation records and analytics."""
import sqlite3
import json
from datetime import datetime
from pathlib import Path

DB_PATH = Path(__file__).parent / "mitaoe_chatbot.db"


def get_connection():
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_connection()
    c = conn.cursor()

    c.execute("""
        CREATE TABLE IF NOT EXISTS conversations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT NOT NULL,
            user_type TEXT DEFAULT 'unknown',
            category TEXT NOT NULL,
            confidence REAL,
            intent TEXT,
            user_message TEXT NOT NULL,
            bot_response TEXT NOT NULL,
            response_time_ms INTEGER,
            tokens_used INTEGER,
            satisfaction_score INTEGER,
            timestamp TEXT NOT NULL,
            ip_address TEXT
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT UNIQUE NOT NULL,
            user_name TEXT,
            user_type TEXT,
            started_at TEXT NOT NULL,
            last_active TEXT NOT NULL,
            message_count INTEGER DEFAULT 0,
            categories_used TEXT DEFAULT '[]'
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS feedback (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT NOT NULL,
            conversation_id INTEGER,
            rating INTEGER NOT NULL,
            comment TEXT,
            timestamp TEXT NOT NULL
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS analytics_daily (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT UNIQUE NOT NULL,
            total_conversations INTEGER DEFAULT 0,
            unique_sessions INTEGER DEFAULT 0,
            admission_queries INTEGER DEFAULT 0,
            student_queries INTEGER DEFAULT 0,
            parent_queries INTEGER DEFAULT 0,
            career_queries INTEGER DEFAULT 0,
            syllabus_queries INTEGER DEFAULT 0,
            fees_queries INTEGER DEFAULT 0,
            general_queries INTEGER DEFAULT 0,
            avg_response_time_ms REAL DEFAULT 0,
            avg_satisfaction REAL DEFAULT 0
        )
    """)

    conn.commit()
    conn.close()


def save_conversation(
    session_id: str,
    category: str,
    confidence: float,
    intent: str,
    user_message: str,
    bot_response: str,
    response_time_ms: int = 0,
    tokens_used: int = 0,
    user_type: str = "unknown",
    ip_address: str = None
) -> int:
    conn = get_connection()
    c = conn.cursor()
    timestamp = datetime.now().isoformat()

    c.execute("""
        INSERT INTO conversations
        (session_id, user_type, category, confidence, intent, user_message, bot_response,
         response_time_ms, tokens_used, timestamp, ip_address)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (session_id, user_type, category, confidence, intent, user_message,
          bot_response, response_time_ms, tokens_used, timestamp, ip_address))

    conv_id = c.lastrowid

    # Update or create session
    c.execute("""
        INSERT INTO sessions (session_id, user_type, started_at, last_active, message_count, categories_used)
        VALUES (?, ?, ?, ?, 1, ?)
        ON CONFLICT(session_id) DO UPDATE SET
            last_active = excluded.last_active,
            message_count = message_count + 1,
            categories_used = categories_used
    """, (session_id, user_type, timestamp, timestamp, json.dumps([category])))

    # Update daily analytics
    today = datetime.now().date().isoformat()
    category_col = f"{category}_queries" if category in [
        "admission", "existing_student", "parent", "career", "syllabus", "fees", "general"
    ] else "general_queries"
    # Rename existing_student to student for column
    if category == "existing_student":
        category_col = "student_queries"

    c.execute(f"""
        INSERT INTO analytics_daily (date, total_conversations, unique_sessions, {category_col})
        VALUES (?, 1, 1, 1)
        ON CONFLICT(date) DO UPDATE SET
            total_conversations = total_conversations + 1,
            {category_col} = {category_col} + 1
    """, (today,))

    conn.commit()
    conn.close()
    return conv_id


def save_feedback(session_id: str, conversation_id: int, rating: int, comment: str = None):
    conn = get_connection()
    c = conn.cursor()
    c.execute("""
        INSERT INTO feedback (session_id, conversation_id, rating, comment, timestamp)
        VALUES (?, ?, ?, ?, ?)
    """, (session_id, conversation_id, rating, comment, datetime.now().isoformat()))
    conn.commit()
    conn.close()


def get_analytics(days: int = 30) -> dict:
    conn = get_connection()
    c = conn.cursor()

    c.execute("""
        SELECT
            COUNT(*) as total_conversations,
            COUNT(DISTINCT session_id) as unique_sessions,
            AVG(response_time_ms) as avg_response_time,
            SUM(CASE WHEN category='admission' THEN 1 ELSE 0 END) as admission_count,
            SUM(CASE WHEN category='existing_student' THEN 1 ELSE 0 END) as student_count,
            SUM(CASE WHEN category='parent' THEN 1 ELSE 0 END) as parent_count,
            SUM(CASE WHEN category='career' THEN 1 ELSE 0 END) as career_count,
            SUM(CASE WHEN category='syllabus' THEN 1 ELSE 0 END) as syllabus_count,
            SUM(CASE WHEN category='fees' THEN 1 ELSE 0 END) as fees_count,
            SUM(CASE WHEN category='general' THEN 1 ELSE 0 END) as general_count
        FROM conversations
        WHERE timestamp >= datetime('now', ?)
    """, (f'-{days} days',))

    row = c.fetchone()
    stats = dict(row) if row else {}

    c.execute("""
        SELECT category, COUNT(*) as count, AVG(confidence) as avg_confidence
        FROM conversations
        WHERE timestamp >= datetime('now', ?)
        GROUP BY category
        ORDER BY count DESC
    """, (f'-{days} days',))
    category_breakdown = [dict(r) for r in c.fetchall()]

    c.execute("""
        SELECT DATE(timestamp) as date, COUNT(*) as count
        FROM conversations
        WHERE timestamp >= datetime('now', ?)
        GROUP BY DATE(timestamp)
        ORDER BY date
    """, (f'-{days} days',))
    daily_trend = [dict(r) for r in c.fetchall()]

    c.execute("""
        SELECT AVG(rating) as avg_rating, COUNT(*) as total_feedback
        FROM feedback
        WHERE timestamp >= datetime('now', ?)
    """, (f'-{days} days',))
    feedback_row = c.fetchone()
    feedback_stats = dict(feedback_row) if feedback_row else {}

    c.execute("""
        SELECT user_message, category, timestamp
        FROM conversations
        ORDER BY timestamp DESC
        LIMIT 20
    """)
    recent = [dict(r) for r in c.fetchall()]

    conn.close()
    return {
        "summary": stats,
        "category_breakdown": category_breakdown,
        "daily_trend": daily_trend,
        "feedback": feedback_stats,
        "recent_conversations": recent
    }


def get_conversation_history(session_id: str, limit: int = 10) -> list:
    conn = get_connection()
    c = conn.cursor()
    c.execute("""
        SELECT user_message, bot_response, category, timestamp
        FROM conversations
        WHERE session_id = ?
        ORDER BY timestamp DESC
        LIMIT ?
    """, (session_id, limit))
    rows = [dict(r) for r in c.fetchall()]
    conn.close()
    return list(reversed(rows))
