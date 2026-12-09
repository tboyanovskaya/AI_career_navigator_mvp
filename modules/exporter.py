import io
import os
from typing import Any, Dict
from docx import Document
from fpdf import FPDF


def create_docx_bytes(
    roadmap_data: Dict[str, Any], user_profile: Dict[str, Any]
) -> bytes:
    """Формирует отчет образовательной траектории в формате DOCX."""
    doc = Document()
    doc.add_heading(
        "Персональная образовательная траектория (г. Новосибирск)", level=1
    )

    doc.add_paragraph(
        f"Профиль ученика: {user_profile.get('grade', '')} | "
        f"Цель: {user_profile.get('target_level', '')} | "
        f"Предметы: {(user_profile.get('subjects') or 'Определены в диалоге')}"
    )

    doc.add_heading("1. Вывод ИИ-наставника", level=2)
    doc.add_paragraph(roadmap_data.get("summary", ""))

    doc.add_heading("2. Подходящие профессии", level=2)
    for prof in roadmap_data.get("top_professions", []):
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(
            f"{prof.get('title')} (Совпадение: {prof.get('match_percent')}%)\n"
        ).bold = True
        p.add_run(f"Почему подходит: {prof.get('reason')}\n")
        p.add_run(f"Экзамены: {prof.get('exams')}\n")
        p.add_run(f"Типичные ошибки: {prof.get('typical_mistakes')}")

    doc.add_heading("3. Пошаговый план развития (Новосибирск и онлайн)", level=2)
    for step in roadmap_data.get("roadmap_steps", []):
        p = doc.add_paragraph()
        p.add_run(
            f"Шаг {step.get('step_number')}. [{step.get('category')}] {step.get('title')} "
            f"(Уровень: {step.get('difficulty')})\n"
        ).bold = True
        p.add_run(step.get("description", ""))

    buffer = io.BytesIO()
    doc.save(buffer)
    buffer.seek(0)
    return buffer.getvalue()


def _find_cyrillic_font() -> str:
    """Ищет системный TTF-шрифт с поддержкой кириллицы (Linux/Docker/Windows/macOS)."""
    candidates = [
        "DejaVuSans.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "C:/Windows/Fonts/arial.ttf",
        "/System/Library/Fonts/Supplemental/Arial Unicode.ttf",
        "/Library/Fonts/Arial Unicode.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            return path
    return ""


def create_pdf_bytes(
    roadmap_data: Dict[str, Any], user_profile: Dict[str, Any]
) -> bytes:
    """Формирует отчет образовательной траектории в формате PDF."""
    pdf = FPDF()
    pdf.add_page()

    font_path = _find_cyrillic_font()
    if font_path:
        pdf.add_font("CustomFont", "", font_path, uni=True)
        pdf.set_font("CustomFont", size=14)
    else:
        pdf.set_font("Helvetica", size=12)

    pdf.cell(
        0,
        10,
        "Навигатор профессий: Образовательная траектория (Новосибирск)",
        ln=True,
    )
    if font_path:
        pdf.set_font("CustomFont", size=10)

    pdf.multi_cell(
        0,
        7,
        f"Ученик: {user_profile.get('grade', '')} | Цель: {user_profile.get('target_level', '')} | "
        f"Предметы: {(user_profile.get('subjects') or 'Определены в диалоге')}\n\n"
        f"Вывод ИИ: {roadmap_data.get('summary', '')}\n",
    )

    pdf.ln(3)
    if font_path:
        pdf.set_font("CustomFont", size=12)
    pdf.cell(0, 8, "Рекомендуемые профессии:", ln=True)
    if font_path:
        pdf.set_font("CustomFont", size=10)

    for prof in roadmap_data.get("top_professions", []):
        pdf.multi_cell(
            0,
            6,
            f"• {prof.get('title')} ({prof.get('match_percent')}%)\n"
            f"  Аргументация: {prof.get('reason')}\n"
            f"  Экзамены: {prof.get('exams')}\n"
            f"  Ошибки абитуриентов: {prof.get('typical_mistakes')}\n",
        )
        pdf.ln(2)

    if font_path:
        pdf.set_font("CustomFont", size=12)
    pdf.cell(0, 8, "Пошаговый план развития:", ln=True)
    if font_path:
        pdf.set_font("CustomFont", size=10)

    for step in roadmap_data.get("roadmap_steps", []):
        pdf.multi_cell(
            0,
            6,
            f"{step.get('step_number')}. [{step.get('category')}] {step.get('title')} ({step.get('difficulty')})\n"
            f"   {step.get('description')}\n",
        )
        pdf.ln(1)

    return bytes(pdf.output())
