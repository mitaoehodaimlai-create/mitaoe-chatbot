"""
Admin Alert System — detects when human intervention is needed
and sends email + stores in-app alerts for the admin panel.
"""
import smtplib
import sqlite3
import json
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from pathlib import Path
import os

DB_PATH = Path(__file__).parent / "mitaoe_chatbot.db"

# ── Escalation trigger keywords ───────────────────────────────────────────────
ESCALATION_PHRASES = [
    "speak to human", "real person", "talk to someone", "not helpful",
    "wrong answer", "incorrect", "want to complain", "escalate",
    "principal", "urgent", "emergency", "call me", "contact me",
    "not satisfied", "frustrated", "angry", "useless", "bad response",
    "human agent", "live agent", "staff", "officer",
]

LOW_CONFIDENCE_THRESHOLD = 0.60   # alert if router confidence < 60%
POOR_RATING_THRESHOLD    = 2      # alert if feedback rating ≤ 2 stars


# ── DB setup ──────────────────────────────────────────────────────────────────
def _conn():
    c = sqlite3.connect(str(DB_PATH))
    c.row_factory = sqlite3.Row
    return c


def init_alerts_db():
    conn = _conn()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS admin_alerts (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            alert_type    TEXT    NOT NULL,
            priority      TEXT    NOT NULL DEFAULT 'medium',
            session_id    TEXT    NOT NULL,
            conversation_id INTEGER,
            user_message  TEXT,
            bot_response  TEXT,
            category      TEXT,
            confidence    REAL,
            rating        INTEGER,
            note          TEXT,
            status        TEXT    NOT NULL DEFAULT 'open',
            admin_reply   TEXT,
            created_at    TEXT    NOT NULL,
            resolved_at   TEXT
        )
    """)
    conn.commit()
    conn.close()


# ── Alert creation ────────────────────────────────────────────────────────────
def create_alert(
    alert_type: str,
    session_id: str,
    conversation_id: int = None,
    user_message: str = None,
    bot_response: str = None,
    category: str = None,
    confidence: float = None,
    rating: int = None,
    note: str = None,
    priority: str = "medium",
) -> int:
    conn = _conn()
    cur = conn.execute("""
        INSERT INTO admin_alerts
            (alert_type, priority, session_id, conversation_id, user_message,
             bot_response, category, confidence, rating, note, status, created_at)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
    """, (alert_type, priority, session_id, conversation_id, user_message,
          bot_response, category, confidence, rating, note,
          "open", datetime.now().isoformat()))
    alert_id = cur.lastrowid
    conn.commit()
    conn.close()
    return alert_id


# ── Trigger evaluation ────────────────────────────────────────────────────────
def evaluate_and_alert(
    session_id: str,
    conversation_id: int,
    user_message: str,
    bot_response: str,
    category: str,
    confidence: float,
) -> dict | None:
    """
    Called after every chat response.
    Returns alert info if an alert was raised, else None.
    """
    msg_lower = user_message.lower()

    # 1. Escalation keyword detected
    if any(phrase in msg_lower for phrase in ESCALATION_PHRASES):
        alert_id = create_alert(
            alert_type="escalation_request",
            priority="high",
            session_id=session_id,
            conversation_id=conversation_id,
            user_message=user_message,
            bot_response=bot_response,
            category=category,
            confidence=confidence,
            note="User explicitly requested human intervention.",
        )
        _send_email_alert(
            subject="🚨 [HIGH] Escalation Request — MITAOE Chatbot",
            alert_type="Escalation Request",
            priority="HIGH",
            session_id=session_id,
            user_message=user_message,
            bot_response=bot_response,
            note="User asked to speak to a human / escalate.",
        )
        return {"alert_id": alert_id, "type": "escalation_request", "priority": "high"}

    # 2. Low routing confidence
    if confidence is not None and confidence < LOW_CONFIDENCE_THRESHOLD:
        alert_id = create_alert(
            alert_type="low_confidence",
            priority="medium",
            session_id=session_id,
            conversation_id=conversation_id,
            user_message=user_message,
            bot_response=bot_response,
            category=category,
            confidence=confidence,
            note=f"Router confidence was only {confidence:.0%} — response may be inaccurate.",
        )
        _send_email_alert(
            subject="⚠️ [MEDIUM] Low Confidence Response — MITAOE Chatbot",
            alert_type="Low Confidence Routing",
            priority="MEDIUM",
            session_id=session_id,
            user_message=user_message,
            bot_response=bot_response,
            note=f"Confidence: {confidence:.0%}. Admin should review.",
        )
        return {"alert_id": alert_id, "type": "low_confidence", "priority": "medium"}

    return None


def alert_on_poor_feedback(
    session_id: str,
    conversation_id: int,
    rating: int,
    comment: str,
):
    """Called when user submits a rating ≤ 2."""
    if rating <= POOR_RATING_THRESHOLD:
        alert_id = create_alert(
            alert_type="poor_feedback",
            priority="medium",
            session_id=session_id,
            conversation_id=conversation_id,
            rating=rating,
            note=f"User rated {rating}/5. Comment: {comment or 'none'}",
        )
        _send_email_alert(
            subject=f"👎 [MEDIUM] Poor Feedback ({rating}/5) — MITAOE Chatbot",
            alert_type="Poor User Feedback",
            priority="MEDIUM",
            session_id=session_id,
            user_message="(see conversation history)",
            bot_response="(see conversation history)",
            note=f"Rating: {rating}/5\nUser comment: {comment or 'none'}",
        )
        return alert_id
    return None


# ── Email sender ──────────────────────────────────────────────────────────────
def _send_email_alert(
    subject: str,
    alert_type: str,
    priority: str,
    session_id: str,
    user_message: str,
    bot_response: str,
    note: str,
):
    """Send email to ADMIN_EMAIL if SMTP env vars are configured."""
    smtp_host   = os.getenv("SMTP_HOST")
    smtp_port   = int(os.getenv("SMTP_PORT", "587"))
    smtp_user   = os.getenv("SMTP_USER")
    smtp_pass   = os.getenv("SMTP_PASS")
    admin_email = os.getenv("ADMIN_EMAIL")

    if not all([smtp_host, smtp_user, smtp_pass, admin_email]):
        # Email not configured — skip silently (alert still saved to DB)
        return

    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"]    = smtp_user
        msg["To"]      = admin_email

        body = f"""
        <html><body style="font-family:sans-serif;max-width:600px;margin:auto">
        <div style="background:#1a3c6e;color:white;padding:20px;border-radius:8px 8px 0 0">
          <h2 style="margin:0">MITAOE Chatbot Admin Alert</h2>
          <p style="margin:4px 0 0;opacity:.8">Priority: <strong>{priority}</strong></p>
        </div>
        <div style="background:#f8fafc;padding:20px;border:1px solid #d1dce8">
          <table style="width:100%;border-collapse:collapse">
            <tr><td style="padding:8px;font-weight:600;color:#5a6a7e;width:140px">Alert Type</td>
                <td style="padding:8px">{alert_type}</td></tr>
            <tr style="background:white"><td style="padding:8px;font-weight:600;color:#5a6a7e">Session ID</td>
                <td style="padding:8px;font-family:monospace">{session_id}</td></tr>
            <tr><td style="padding:8px;font-weight:600;color:#5a6a7e">Time</td>
                <td style="padding:8px">{datetime.now().strftime('%d %b %Y, %I:%M %p')}</td></tr>
            <tr style="background:white"><td style="padding:8px;font-weight:600;color:#5a6a7e">Note</td>
                <td style="padding:8px">{note}</td></tr>
          </table>
          <div style="margin-top:16px">
            <p style="font-weight:600;margin-bottom:6px;color:#1a3c6e">User Message:</p>
            <div style="background:white;border:1px solid #d1dce8;border-radius:6px;padding:12px">{user_message}</div>
          </div>
          <div style="margin-top:12px">
            <p style="font-weight:600;margin-bottom:6px;color:#1a3c6e">Bot Response:</p>
            <div style="background:white;border:1px solid #d1dce8;border-radius:6px;padding:12px">{bot_response[:500]}{'...' if len(bot_response)>500 else ''}</div>
          </div>
          <div style="margin-top:20px;text-align:center">
            <a href="{os.getenv('APP_URL','http://localhost:8765')}/static/admin.html"
               style="background:#e8720c;color:white;padding:12px 28px;border-radius:6px;text-decoration:none;font-weight:600">
              Open Admin Panel →
            </a>
          </div>
        </div>
        </body></html>
        """
        msg.attach(MIMEText(body, "html"))

        with smtplib.SMTP(smtp_host, smtp_port) as server:
            server.starttls()
            server.login(smtp_user, smtp_pass)
            server.sendmail(smtp_user, admin_email, msg.as_string())

    except Exception as e:
        print(f"[ALERT] Email send failed: {e}")


# ── Admin queries ─────────────────────────────────────────────────────────────
def get_alerts(status: str = "open", limit: int = 50) -> list:
    conn = _conn()
    rows = conn.execute("""
        SELECT * FROM admin_alerts
        WHERE status = ?
        ORDER BY
            CASE priority WHEN 'high' THEN 1 WHEN 'medium' THEN 2 ELSE 3 END,
            created_at DESC
        LIMIT ?
    """, (status, limit)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def resolve_alert(alert_id: int, admin_reply: str = None):
    conn = _conn()
    conn.execute("""
        UPDATE admin_alerts
        SET status='resolved', admin_reply=?, resolved_at=?
        WHERE id=?
    """, (admin_reply, datetime.now().isoformat(), alert_id))
    conn.commit()
    conn.close()


def get_alert_counts() -> dict:
    conn = _conn()
    row = conn.execute("""
        SELECT
            SUM(status='open') as open_count,
            SUM(status='open' AND priority='high') as high_count,
            SUM(status='open' AND priority='medium') as medium_count,
            SUM(status='resolved') as resolved_count
        FROM admin_alerts
    """).fetchone()
    conn.close()
    return dict(row) if row else {}
