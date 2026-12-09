import json
from typing import List, Dict, Any, Optional
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from pydantic import BaseModel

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

app = FastAPI(title="Траектория.ИИ API", version="1.0.0")

# Разрешаем запросы с любого фронтенда (localhost, Vercel и др.)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000", "*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


MAX_REQUESTS_PER_SESSION = 20
agent = CareerAgent()

with open("data/catalog_nsk.json", "r", encoding="utf-8") as f:
    CATALOG_DATA = json.load(f)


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


class SavePlanRequest(BaseModel):
    session_id: str
    user_profile: Dict[str, Any]
    roadmap_data: Dict[str, Any]


@app.get("/api/health")
def health_check():
    return {"status": "ok", "stats": get_global_stats()}


@app.post("/api/session")
def api_create_session():
    """Создает новую сессию с нейтральным стартовым вопросом."""
    sid = create_session()
    sess = get_session(sid)
    welcome_msg = (
        "Привет! Я твой ИИ-наставник по профориентации в Новосибирске. "
        "Я не буду мучить тебя скучными тестами на 100 вопросов. Расскажи немного о себе: "
        "какие предметы в школе даются легче всего, чем любишь заниматься в свободное время и какие задачи тебе реально интересны?"
    )
    sess["chat_history"] = [{"role": "assistant", "content": welcome_msg}]
    save_session(sid, sess["user_profile"], sess["chat_history"], sess["roadmap_data"])
    return sess


@app.get("/api/session/{session_id}")
def api_get_session(session_id: str):
    sess = get_session(session_id)
    if not sess:
        raise HTTPException(status_code=404, detail="Сессия не найдена")
    return sess


@app.post("/api/upload/{session_id}")
async def api_upload_portfolio(session_id: str, file: UploadFile = File(...)):
    """Парсит загруженный PDF/DOCX/TXT и сохраняет текст в профиль сессии."""
    sess = get_session(session_id)
    if not sess:
        raise HTTPException(status_code=404, detail="Сессия не найдена")

    extracted = extract_text_from_file(file.file)
    profile = sess["user_profile"]
    profile["portfolio_text"] = extracted
    profile["portfolio_filename"] = file.filename
    save_session(session_id, profile, sess["chat_history"], sess["roadmap_data"])
    return {"filename": file.filename, "chars": len(extracted), "portfolio_text": extracted}


@app.post("/api/chat")
def api_chat(req: ChatRequest):
    """Один шаг адаптивного интервью с GigaChat."""
    allowed, count = check_and_increment_limit(req.session_id, MAX_REQUESTS_PER_SESSION)
    if not allowed:
        raise HTTPException(status_code=429, detail="Достигнут лимит запросов к ИИ на одну сессию")

    sess = get_session(req.session_id)
    if not sess:
        raise HTTPException(status_code=404, detail="Сессия не найдена")

    # Сохраняем актуальное портфолио из БД, если оно было загружено ранее
    merged_profile = {**sess["user_profile"], **req.user_profile}
    history = sess["chat_history"] + [{"role": "user", "content": req.message}]

    reply = agent.chat_step(history, merged_profile)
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
    """Генерирует карту профессий и пошаговый план для Новосибирска."""
    allowed, count = check_and_increment_limit(req.session_id, MAX_REQUESTS_PER_SESSION)
    if not allowed:
        raise HTTPException(status_code=429, detail="Лимит запросов исчерпан")

    sess = get_session(req.session_id)
    if not sess:
        raise HTTPException(status_code=404, detail="Сессия не найдена")

    merged_profile = {**sess["user_profile"], **req.user_profile}
    plan = agent.generate_roadmap(sess["chat_history"], merged_profile, CATALOG_DATA)
    save_session(req.session_id, merged_profile, sess["chat_history"], plan)
    return {"roadmap_data": plan, "request_count": count}


@app.post("/api/roadmap/recalculate")
def api_recalculate_roadmap(req: RecalculateRequest):
    """Пересчитывает план с помощью ИИ при изменении параметров или ручных правках."""
    allowed, count = check_and_increment_limit(req.session_id, MAX_REQUESTS_PER_SESSION)
    if not allowed:
        raise HTTPException(status_code=429, detail="Лимит запросов исчерпан")

    sess = get_session(req.session_id)
    if not sess:
        raise HTTPException(status_code=404, detail="Сессия не найдена")

    updated_plan = agent.recalculate_plan(req.roadmap_data, req.user_edits, CATALOG_DATA)
    save_session(req.session_id, sess["user_profile"], sess["chat_history"], updated_plan)
    return {"roadmap_data": updated_plan, "request_count": count}


@app.post("/api/roadmap/save")
def api_save_manual_edits(req: SavePlanRequest):
    """Сохраняет ручные правки шагов без обращения к LLM."""
    sess = get_session(req.session_id)
    if not sess:
        raise HTTPException(status_code=404, detail="Сессия не найдена")
    save_session(req.session_id, req.user_profile, sess["chat_history"], req.roadmap_data)
    return {"status": "saved"}


@app.get("/api/export/pdf/{session_id}")
def api_export_pdf(session_id: str):
    sess = get_session(session_id)
    if not sess or not sess["roadmap_data"]:
        raise HTTPException(status_code=404, detail="Траектория не найдена")
    pdf_bytes = create_pdf_bytes(sess["roadmap_data"], sess["user_profile"])
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=trajectory_nsk_{session_id}.pdf"},
    )


@app.get("/api/export/docx/{session_id}")
def api_export_docx(session_id: str):
    sess = get_session(session_id)
    if not sess or not sess["roadmap_data"]:
        raise HTTPException(status_code=404, detail="Траектория не найдена")
    docx_bytes = create_docx_bytes(sess["roadmap_data"], sess["user_profile"])
    return Response(
        content=docx_bytes,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f"attachment; filename=trajectory_nsk_{session_id}.docx"},
    )
