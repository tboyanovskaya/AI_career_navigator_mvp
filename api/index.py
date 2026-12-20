import io
import os
import sys
import json
from typing import Dict, Any
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from pydantic import BaseModel

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

import modules.db as db_module

if os.environ.get("VERCEL") or not os.access(ROOT_DIR, os.W_OK):
    db_module.DB_PATH = "/tmp/career_navigator.db"

# Умный импорт: сначала берём копию из папки api/ (чтобы Vercel точно упаковал),
# а если её нет (локальный запуск) — из modules/
try:
    from api.ai_agent import CareerAgent
except ImportError:
    from modules.ai_agent import CareerAgent

from modules.file_parser import extract_text_from_file
from modules.db import (
    create_session,
    get_session,
    save_session,
    check_and_increment_limit,
    get_global_stats,
)
from modules.exporter import create_docx_bytes, create_pdf_bytes

app = FastAPI(title="Траектория.ИИ API", version="1.2.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

MAX_REQUESTS_PER_SESSION = 20
agent = CareerAgent()

# Умный поиск каталога: сначала рядом с index.py (в api/), потом в корневой data/
_local_catalog = os.path.join(os.path.dirname(os.path.abspath(__file__)), "catalog_nsk.json")
if os.path.exists(_local_catalog):
    CATALOG_PATH = _local_catalog
else:
    CATALOG_PATH = os.path.join(ROOT_DIR, "data", "catalog_nsk.json")

with open(CATALOG_PATH, "r", encoding="utf-8") as f:
    CATALOG_DATA = json.load(f)


class _FileWrapper:
    def __init__(self, filename: str, content: bytes):
        self.name = filename
        self._stream = io.BytesIO(content)

    def read(self):
        return self._stream.read()

    def seek(self, pos: int):
        return self._stream.seek(pos)


class ChatRequest(BaseModel):
    session_id: str
    message: str
    user_profile: Dict[str, Any]


class GenerateRequest(BaseModel):
    session_id: str
    user_profile: Dict[str, Any]


class RecalculateRequest(BaseModel):
    session_id: str
    roadmap_data: Dict[str, Any]
    user_edits: str
    user_profile: Dict[str, Any] = {}


class SavePlanRequest(BaseModel):
    session_id: str
    user_profile: Dict[str, Any]
    roadmap_data: Dict[str, Any]


@app.get("/api/health")
def health_check():
    return {"status": "ok", "stats": get_global_stats()}


@app.post("/api/session")
def api_create_session():
    try:
        sid = create_session()
        sess = get_session(sid)
        welcome_msg = "Привет! Я твой ИИ-наставник по профориентации. Расскажи, что тебе интересно в школе или чем любишь заниматься?"
        sess["chat_history"] = [{"role": "assistant", "content": welcome_msg}]
        save_session(sid, sess["user_profile"], sess["chat_history"], sess["roadmap_data"])
        return sess
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Ошибка БД при создании сессии: {type(e).__name__}: {str(e)}",
        )


@app.get("/api/session/{session_id}")
def api_get_session(session_id: str):
    sess = get_session(session_id)
    if not sess:
        raise HTTPException(status_code=404, detail="Сессия не найдена")
    return sess


@app.post("/api/upload/{session_id}")
async def api_upload_portfolio(session_id: str, file: UploadFile = File(...)):
    sess = get_session(session_id)
    if not sess:
        save_session(session_id, {}, [], {})
        sess = get_session(session_id)

    raw_bytes = await file.read()
    wrapped = _FileWrapper(file.filename or "document.txt", raw_bytes)
    extracted = extract_text_from_file(wrapped)

    profile = sess["user_profile"]
    profile["portfolio_text"] = extracted
    profile["portfolio_filename"] = file.filename
    save_session(session_id, profile, sess["chat_history"], sess["roadmap_data"])
    return {"filename": file.filename, "chars": len(extracted), "portfolio_text": extracted}


@app.post("/api/chat")
def api_chat(req: ChatRequest):
    sess = get_session(req.session_id)
    if not sess:
        save_session(req.session_id, req.user_profile, [], {})
        sess = get_session(req.session_id)

    allowed, count = check_and_increment_limit(req.session_id, MAX_REQUESTS_PER_SESSION)
    if not allowed:
        raise HTTPException(
            status_code=429,
            detail="Достигнут лимит запросов к ИИ на одну сессию",
        )

    merged_profile = {**sess["user_profile"], **req.user_profile}
    history = sess["chat_history"] + [{"role": "user", "content": req.message}]

    filled_slots = agent._filled_slots(merged_profile)

    print(
        f"[API/chat] session={req.session_id}, history_len={len(history)}, "
        f"filled_slots={filled_slots}, profile_keys={list(merged_profile.keys())}",
        flush=True,
    )

    try:
        reply = agent.chat_step(history, merged_profile, filled_slots=filled_slots)
    except Exception as e:
        print(f"[API/chat] ERROR: {type(e).__name__}: {str(e)}", flush=True)
        raise HTTPException(
            status_code=500,
            detail=f"Ошибка GigaChat: {type(e).__name__}: {str(e)}",
        )

    history.append({"role": "assistant", "content": reply})
    save_session(req.session_id, merged_profile, history, sess["roadmap_data"])
    return {
        "reply": reply,
        "chat_history": history,
        "request_count": count,
        "max_requests": MAX_REQUESTS_PER_SESSION,
    }


@app.post("/api/roadmap/generate")
def api_generate_roadmap(req: GenerateRequest):
    sess = get_session(req.session_id)
    if not sess:
        save_session(req.session_id, req.user_profile, [], {})
        sess = get_session(req.session_id)

    allowed, count = check_and_increment_limit(req.session_id, MAX_REQUESTS_PER_SESSION)
    if not allowed:
        raise HTTPException(status_code=429, detail="Лимит запросов исчерпан")

    merged_profile = {**sess["user_profile"], **req.user_profile}

    print(
        f"[API/roadmap/generate] session={req.session_id}, "
        f"history_len={len(sess['chat_history'])}",
        flush=True,
    )

    try:
        plan = agent.generate_roadmap(sess["chat_history"], merged_profile, CATALOG_DATA)
    except Exception as e:
        print(f"[API/roadmap/generate] ERROR: {type(e).__name__}: {str(e)}", flush=True)
        raise HTTPException(
            status_code=500,
            detail=f"Ошибка генерации GigaChat: {type(e).__name__}: {str(e)}",
        )

    save_session(req.session_id, merged_profile, sess["chat_history"], plan)
    return {"roadmap_data": plan, "request_count": count}


@app.post("/api/roadmap/recalculate")
def api_recalculate_roadmap(req: RecalculateRequest):
    sess = get_session(req.session_id)
    if not sess:
        save_session(req.session_id, req.user_profile, [], {})
        sess = get_session(req.session_id)

    allowed, count = check_and_increment_limit(req.session_id, MAX_REQUESTS_PER_SESSION)
    if not allowed:
        raise HTTPException(status_code=429, detail="Лимит запросов исчерпан")

    merged_profile = {**sess["user_profile"], **req.user_profile}

    print(
        f"[API/roadmap/recalculate] session={req.session_id}, "
        f"edits_len={len(req.user_edits)}",
        flush=True,
    )

    try:
        updated_plan = agent.recalculate_plan(
            req.roadmap_data, req.user_edits, merged_profile, CATALOG_DATA
        )
    except Exception as e:
        print(f"[API/roadmap/recalculate] ERROR: {type(e).__name__}: {str(e)}", flush=True)
        raise HTTPException(
            status_code=500,
            detail=f"Ошибка пересчета GigaChat: {type(e).__name__}: {str(e)}",
        )

    save_session(req.session_id, merged_profile, sess["chat_history"], updated_plan)
    return {"roadmap_data": updated_plan, "request_count": count}


@app.post("/api/roadmap/save")
def api_save_manual_edits(req: SavePlanRequest):
    sess = get_session(req.session_id)
    if not sess:
        save_session(req.session_id, req.user_profile, [], req.roadmap_data)
        return {"status": "saved"}
    merged_profile = {**sess["user_profile"], **req.user_profile}
    save_session(req.session_id, merged_profile, sess["chat_history"], req.roadmap_data)
    return {"status": "saved"}


@app.get("/api/export/pdf/{session_id}")
def api_export_pdf(session_id: str, signature: str = ""):
    sess = get_session(session_id)
    if not sess or not sess["roadmap_data"]:
        raise HTTPException(status_code=404, detail="Траектория не найдена")
    pdf_bytes = create_pdf_bytes(
        sess["roadmap_data"], sess["user_profile"], signature=signature
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f"attachment; filename=trajectory_nsk_{session_id}.pdf"
        },
    )


@app.get("/api/export/docx/{session_id}")
def api_export_docx(session_id: str, signature: str = ""):
    sess = get_session(session_id)
    if not sess or not sess["roadmap_data"]:
        raise HTTPException(status_code=404, detail="Траектория не найдена")
    docx_bytes = create_docx_bytes(
        sess["roadmap_data"], sess["user_profile"], signature=signature
    )
    return Response(
        content=docx_bytes,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={
            "Content-Disposition": f"attachment; filename=trajectory_nsk_{session_id}.docx"
        },
    )