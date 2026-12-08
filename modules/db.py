import sqlite3
import json
import uuid
from datetime import datetime
from typing import Optional, Dict, Any

DB_PATH = "career_navigator.db"


def init_db():
    """Создает таблицу сессий, если она еще не существует."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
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
    conn.close()


def create_session() -> str:
    """Создает новую изолированную сессию и возвращает её UUID."""
    init_db()
    session_id = str(uuid.uuid4())[:8]  # короткий удобный ID для ссылки
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    default_profile = {
        "grade": "9 класс",
        "target_level": "Вуз",
        "subjects": "Математика, Информатика",
        "budget": "Бесплатные курсы и бюджет",
        "portfolio_text": "",
    }
    cursor.execute(
        """
        INSERT INTO sessions (session_id, created_at, request_count, user_profile, chat_history, roadmap_data)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            session_id,
            datetime.now().isoformat(),
            0,
            json.dumps(default_profile, ensure_ascii=False),
            json.dumps([], ensure_ascii=False),
            json.dumps({}, ensure_ascii=False),
        ),
    )
    conn.commit()
    conn.close()
    return session_id


def get_session(session_id: str) -> Optional[Dict[str, Any]]:
    """Загружает данные конкретной сессии по session_id."""
    init_db()
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT session_id, created_at, request_count, user_profile, chat_history, roadmap_data FROM sessions WHERE session_id = ?",
        (session_id,),
    )
    row = cursor.fetchone()
    conn.close()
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
    """Сохраняет обновленное состояние сессии в БД."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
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
    conn.commit()
    conn.close()


def check_and_increment_limit(session_id: str, max_requests: int = 20) -> tuple[bool, int]:
    """
    Проверяет, не превышен ли лимит запросов к LLM на сессию.
    Возвращает (разрешено_ли, текущее_количество_запросов).
    """
    session = get_session(session_id)
    if not session:
        return False, max_requests
    current = session["request_count"]
    if current >= max_requests:
        return False, current

    new_count = current + 1
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE sessions SET request_count = ? WHERE session_id = ?",
        (new_count, session_id),
    )
    conn.commit()
    conn.close()
    return True, new_count


def get_global_stats() -> Dict[str, int]:
    """Возвращает общую статистику использования сервиса для отображения в UI."""
    init_db()
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*), SUM(request_count) FROM sessions")
    row = cursor.fetchone()
    conn.close()
    return {
        "total_sessions": row[0] or 0,
        "total_ai_requests": row[1] or 0,
    }
