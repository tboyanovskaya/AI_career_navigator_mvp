import io
import os
from typing import Dict, Any
from docx import Document
from fpdf import FPDF


def create_docx_bytes(roadmap_data: Dict[str, Any], user_profile: Dict[str, Any]) -> bytes:
    """Формирует отчет образовательной траектории в формате DOCX."""
    doc = Document()
    doc.add_heading("Персональная образовательная траектория (г. Новосибирск)", level=1)

    subjects = user_profile.get("subjects") or "определены в ходе интервью"
    doc.add_paragraph(
        f"Профиль ученика: {user_profile.get('grade', '9 класс')} | "
        f"Цель: {user_profile.get('target_level', 'Вуз / ССУЗ')} | "
        f"Предметы: {subjects}"
    )

    doc.add_heading("1. Вывод ИИ-наставника", level=2)
    doc.add_paragraph(roadmap_data.get("summary", ""))

    doc.add_heading("2. Подходящие профессии", level=2)
    for prof in roadmap_data.get("top_professions", []):
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(f"{prof.get('title', '')} (Совпадение: {prof.get('match_percent', 0)}%)\n").bold = True
        p.add_run(f"Почему подходит: {prof.get('reason', '')}\n")
        p.add_run(f"Экзамены: {prof.get('exams', '')}\n")
        mistakes = prof.get("typical_mistakes", "")
        if isinstance(mistakes, list):
            mistakes = "; ".join(mistakes)
        p.add_run(f"Типичные ошибки: {mistakes}")

    doc.add_heading("3. Пошаговый план развития (Новосибирск и онлайн)", level=2)
    for idx, step in enumerate(roadmap_data.get("roadmap_steps", []), start=1):
        step_num = step.get("step_number", idx)
        p = doc.add_paragraph()
        p.add_run(
            f"Шаг {step_num}. [{step.get('category', '')}] {step.get('title', '')} "
            f"(Уровень: {step.get('difficulty', '')})\n"
        ).bold = True
        p.add_run(step.get("description", ""))

    buffer = io.BytesIO()
    doc.save(buffer)
    buffer.seek(0)
    return buffer.getvalue()


def _find_cyrillic_font() -> str:
    """Ищет системный TTF-шрифт с поддержкой кириллицы (Windows/Linux/Docker/macOS)."""
    candidates = [
        "DejaVuSans.ttf",
        "C:\\Windows\\Fonts\\arial.ttf",
        "C:\\Windows\\Fonts\\calibri.ttf",
        "C:\\Windows\\Fonts\\DejaVuSans.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/System/Library/Fonts/Supplemental/Arial Unicode.ttf",
        "/Library/Fonts/Arial Unicode.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            return path
    return ""


def create_pdf_bytes(roadmap_data: Dict[str, Any], user_profile: Dict[str, Any]) -> bytes:
    """Формирует отчет образовательной траектории в формате PDF с поддержкой кириллицы."""
    pdf = FPDF()
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=15)

    font_path = _find_cyrillic_font()
    use_custom = False
    if font_path:
        try:
            pdf.add_font("CustomFont", "", font_path)
            pdf.set_font("CustomFont", size=14)
            use_custom = True
        except Exception:
            pdf.set_font("Helvetica", size=12)
    else:
        pdf.set_font("Helvetica", size=12)

    def safe_txt(text: Any) -> str:
        s = str(text or "")
        return s if use_custom else s.encode("latin-1", "replace").decode("latin-1")

    pdf.multi_cell(0, 10, safe_txt("Навигатор профессий: Образовательная траектория (Новосибирск)"))
    if use_custom:
        pdf.set_font("CustomFont", size=10)

    subjects = user_profile.get("subjects") or "определены в ходе интервью"
    pdf.multi_cell(
        0,
        6,
        safe_txt(
            f"Ученик: {user_profile.get('grade', '9 класс')} | "
            f"Цель: {user_profile.get('target_level', 'Вуз / ССУЗ')} | "
            f"Предметы: {subjects}\n\n"
            f"Вывод ИИ: {roadmap_data.get('summary', '')}\n"
        ),
    )

    pdf.ln(3)
    if use_custom:
        pdf.set_font("CustomFont", size=12)
    pdf.multi_cell(0, 8, safe_txt("Рекомендуемые профессии:"))
    if use_custom:
        pdf.set_font("CustomFont", size=10)

    for prof in roadmap_data.get("top_professions", []):
        mistakes = prof.get("typical_mistakes", "")
        if isinstance(mistakes, list):
            mistakes = "; ".join(mistakes)
        pdf.multi_cell(
            0,
            6,
            safe_txt(
                f"• {prof.get('title', '')} ({prof.get('match_percent', 0)}%)\n"
                f"  Аргументация: {prof.get('reason', '')}\n"
                f"  Экзамены: {prof.get('exams', '')}\n"
                f"  Ошибки абитуриентов: {mistakes}\n"
            ),
        )
        pdf.ln(2)

    if use_custom:
        pdf.set_font("CustomFont", size=12)
    pdf.multi_cell(0, 8, safe_txt("Пошаговый план развития:"))
    if use_custom:
        pdf.set_font("CustomFont", size=10)

    for idx, step in enumerate(roadmap_data.get("roadmap_steps", []), start=1):
        step_num = step.get("step_number", idx)
        pdf.multi_cell(
            0,
            6,
            safe_txt(
                f"{step_num}. [{step.get('category', '')}] {step.get('title', '')} ({step.get('difficulty', '')})\n"
                f"   {step.get('description', '')}\n"
            ),
        )
        pdf.ln(1)

    out = pdf.output()
    return bytes(out) if isinstance(out, (bytes, bytearray)) else out.encode("latin1")
