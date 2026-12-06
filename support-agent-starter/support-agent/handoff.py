"""Live-chat storage for human handoff (separate SQLite file, shared by the customer page and the Admin page).

chat status:  bot -> waiting_human -> human_active -> resolved      (admin can also hand back: -> bot)
"""
import json
import sqlite3
from datetime import datetime
from uuid import uuid4

from config import ROOT

DB_PATH = ROOT / "data" / "live_chat.db"
OPEN_STATUSES = ("waiting_human", "human_active")


def _conn():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    return conn


def _now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def init():
    conn = _conn()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS chats (
            chat_id TEXT PRIMARY KEY, customer_name TEXT, contact TEXT,
            status TEXT DEFAULT 'bot', ticket_no INTEGER, summary TEXT, created_at TEXT);
        CREATE TABLE IF NOT EXISTS chat_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT, chat_id TEXT, sender TEXT,
            text TEXT, meta TEXT, created_at TEXT);
    """)
    conn.commit()
    conn.close()


def new_chat(name, contact):
    chat_id = uuid4().hex[:8]
    conn = _conn()
    conn.execute("INSERT INTO chats (chat_id, customer_name, contact, status, created_at) VALUES (?,?,?,?,?)",
                 (chat_id, name, contact, "bot", _now()))
    conn.commit()
    conn.close()
    return chat_id


def add_msg(chat_id, sender, text, meta=None):
    """sender: customer / bot / agent. meta: optional JSON string (tool calls)."""
    conn = _conn()
    conn.execute("INSERT INTO chat_log (chat_id, sender, text, meta, created_at) VALUES (?,?,?,?,?)",
                 (chat_id, sender, text, meta, _now()))
    conn.commit()
    conn.close()


def get_msgs(chat_id):
    conn = _conn()
    rows = conn.execute("SELECT * FROM chat_log WHERE chat_id = ? ORDER BY id", (chat_id,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_chat(chat_id):
    conn = _conn()
    row = conn.execute("SELECT * FROM chats WHERE chat_id = ?", (chat_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def set_status(chat_id, status, summary=None):
    """Change status. The first time a chat goes to a human it gets the next ticket number."""
    conn = _conn()
    if status == "waiting_human":
        row = conn.execute("SELECT ticket_no FROM chats WHERE chat_id = ?", (chat_id,)).fetchone()
        if row and row["ticket_no"] is None:
            nxt = conn.execute("SELECT COALESCE(MAX(ticket_no), 0) + 1 FROM chats").fetchone()[0]
            conn.execute("UPDATE chats SET ticket_no = ? WHERE chat_id = ?", (nxt, chat_id))
    conn.execute("UPDATE chats SET status = ? WHERE chat_id = ?", (status, chat_id))
    if summary is not None:
        conn.execute("UPDATE chats SET summary = ? WHERE chat_id = ?", (summary, chat_id))
    conn.commit()
    conn.close()


def open_tickets():
    conn = _conn()
    q = "SELECT * FROM chats WHERE status IN (?,?) ORDER BY ticket_no"
    rows = conn.execute(q, OPEN_STATUSES).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def tool_names(meta):
    try:
        return [c["name"] for c in json.loads(meta)]
    except Exception:
        return []
