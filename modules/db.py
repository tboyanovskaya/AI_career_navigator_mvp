import os
import json
import uuid
import sqlite3
import urllib.request
from datetime import datetime
from typing import Optional, Dict, Any
from dotenv import load_dotenv

load_dotenv()

DB_PATH = "career_navigator.db"

def _get_upstash_creds():
    url = os.getenv("UPSTASH_REDIS_REST_URL", "").strip().rstrip("/")
    token = os.getenv("UPSTASH_REDIS_REST_TOKEN", "").strip()
    return url, token

def _use_redis() -> bool:
    url, token = _get_upstash_creds()
    return bool(url and token)

def _redis_cmd(*args) -> Any:
    """Выполняет команду в Upstash Redis через REST API."""
    url, token = _get_upstash_creds()
    req = urllib.request.Request(
        url,
        data=json.dumps(list(args)).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=10) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        return data.get("result")

def _get_connection():
    conn = sqlite3.connect(DB_PATH, timeout=15.0, check_same_thread=False)
    conn.execute("PRAGMA busy_timeout = 15000;")
    return conn

def init_db():
    if _use_redis():
        return
    with _get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                session_id TEXT PRIMARY KEY,
                created_at TEXT,
                request_count INTEGER DEFAULT 0,
                user_profile TEXT,
                chat_history TEXT,
                roadmap_data TEXT
            )
        """)
        conn.commit()

def create_session() -> str:
    session_id = str(uuid.uuid4())[:8]
    default_profile = {
        "grade": "9 класс",
        "target_level": "Пока не определился",
        "subjects": "",
        "budget": "Только бесплатные курсы и бюджет",
        "portfolio_text": "",
        "portfolio_filename": "",
    }
    session_obj = {
        "session_id": session_id,
        "created_at": datetime.now().isoformat(),
        "request_count": 0,
        "user_profile": default_profile,
        "chat_history": [],
        "roadmap_data": {},
    }

    if _use_redis():
        _redis_cmd("SET", f"session:{session_id}", json.dumps(session_obj, ensure_ascii=False))
        _redis_cmd("INCR", "stats:total_sessions")
        return session_id

    init_db()
    with _get_connection() as conn:
        conn.execute(
            """
            INSERT INTO sessions (session_id, created_at, request_count, user_profile, chat_history, roadmap_data)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                session_id,
                session_obj["created_at"],
                0,
                json.dumps(default_profile, ensure_ascii=False),
                json.dumps([], ensure_ascii=False),
                json.dumps({}, ensure_ascii=False),
            ),
        )
        conn.commit()
    return session_id

def get_session(session_id: str) -> Optional[Dict[str, Any]]:
    if _use_redis():
        raw = _redis_cmd("GET", f"session:{session_id}")
        if not raw:
            return None
        return json.loads(raw)

    init_db()
    with _get_connection() as conn:
        cursor = conn.execute(
            "SELECT session_id, created_at, request_count, user_profile, chat_history, roadmap_data FROM sessions WHERE session_id = ?",
            (session_id,),
        )
        row = cursor.fetchone()

    if not row:
        return None
    return {
        "session_id": row[0],
        "created_at": row[1],
        "request_count": row[2],
        "user_profile": json.loads(row[3] or "{}"),
        "chat_history": json.loads(row[4] or "[]"),
        "roadmap_data": json.loads(row[5] or "{}"),
    }

def save_session(
    session_id: str,
    user_profile: Dict[str, Any],
    chat_history: list,
    roadmap_data: Dict[str, Any],
):
    if _use_redis():
        existing = get_session(session_id)
        if not existing:
            existing = {
                "session_id": session_id,
                "created_at": datetime.now().isoformat(),
                "request_count": 0,
                "user_profile": user_profile,
                "chat_history": chat_history,
                "roadmap_data": roadmap_data,
            }
        else:
            existing["user_profile"] = user_profile
            existing["chat_history"] = chat_history
            existing["roadmap_data"] = roadmap_data
        _redis_cmd("SET", f"session:{session_id}", json.dumps(existing, ensure_ascii=False))
        return

    init_db()
    with _get_connection() as conn:
        cursor = conn.execute("SELECT 1 FROM sessions WHERE session_id = ?", (session_id,))
        if cursor.fetchone():
            conn.execute(
                """
                UPDATE sessions
                SET user_profile = ?, chat_history = ?, roadmap_data = ?
                WHERE session_id = ?
                """,
                (
                    json.dumps(user_profile, ensure_ascii=False),
                    json.dumps(chat_history, ensure_ascii=False),
                    json.dumps(roadmap_data, ensure_ascii=False),
                    session_id,
                ),
            )
        else:
            conn.execute(
                """
                INSERT INTO sessions (session_id, created_at, request_count, user_profile, chat_history, roadmap_data)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    session_id,
                    datetime.now().isoformat(),
                    0,
                    json.dumps(user_profile, ensure_ascii=False),
                    json.dumps(chat_history, ensure_ascii=False),
                    json.dumps(roadmap_data, ensure_ascii=False),
                ),
            )
        conn.commit()

def check_and_increment_limit(session_id: str, max_requests: int = 20) -> tuple[bool, int]:
    session = get_session(session_id)
    if not session:
        return False, max_requests
    current = session["request_count"]
    if current >= max_requests:
        return False, current

    new_count = current + 1

    if _use_redis():
        session["request_count"] = new_count
        _redis_cmd("SET", f"session:{session_id}", json.dumps(session, ensure_ascii=False))
        _redis_cmd("INCR", "stats:total_requests")
        return True, new_count

    with _get_connection() as conn:
        conn.execute(
            "UPDATE sessions SET request_count = ? WHERE session_id = ?",
            (new_count, session_id),
        )
        conn.commit()
    return True, new_count

def get_global_stats() -> Dict[str, int]:
    if _use_redis():
        sessions = _redis_cmd("GET", "stats:total_sessions")
        requests_cnt = _redis_cmd("GET", "stats:total_requests")
        return {
            "total_sessions": int(sessions or 0),
            "total_ai_requests": int(requests_cnt or 0),
        }

    init_db()
    with _get_connection() as conn:
        cursor = conn.execute("SELECT COUNT(*), SUM(request_count) FROM sessions")
        row = cursor.fetchone()
    return {
        "total_sessions": row[0] or 0,
        "total_ai_requests": row[1] or 0,
    }
