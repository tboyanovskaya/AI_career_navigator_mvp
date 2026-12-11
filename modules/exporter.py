import io
import os
from typing import Dict, Any
from docx import Document
from fpdf import FPDF

DISCLAIMER_TEXT = (
    "Примечание: данный маршрут носит рекомендательный характер и сформирован ИИ-помощником "
    "на основе ответов ученика. Окончательный выбор профессии, экзаменов и учебного заведения "
    "остаётся за учеником и его семьёй. Актуальные правила приёма уточняйте на официальных сайтах вузов и ссузов."
)

def create_docx_bytes(roadmap_data: Dict[str, Any], user_profile: Dict[str, Any], signature: str = "") -> bytes:
    """Формирует отчет образовательной траектории в формате DOCX."""
    doc = Document()
    doc.add_heading("Персональная образовательная траектория (г. Новосибирск)", level=1)

    if signature and signature.strip():
        p_sig = doc.add_paragraph()
        p_sig.add_run(f"Ученик: {signature.strip()}").bold = True

    subjects = user_profile.get("subjects") or "определены в ходе интервью"
    doc.add_paragraph(
        f"Профиль: {user_profile.get('grade', '9 класс')} | "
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
        if step.get("url"):
            p.add_run(f"\nСайт: {step.get('url')}")

    doc.add_paragraph("")
    p_disc = doc.add_paragraph(DISCLAIMER_TEXT)
    p_disc.italic = True

    buffer = io.BytesIO()
    doc.save(buffer)
    buffer.seek(0)
    return buffer.getvalue()

def _find_cyrillic_font() -> str:
    candidates = [
        "DejaVuSans.ttf",
        "C:\\Windows\\Fonts\\arial.ttf",
        "C:\\Windows\\Fonts\\tahoma.ttf",
        "C:\\Windows\\Fonts\\DejaVuSans.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/System/Library/Fonts/Supplemental/Arial Unicode.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            return path
    return ""

def create_pdf_bytes(roadmap_data: Dict[str, Any], user_profile: Dict[str, Any], signature: str = "") -> bytes:
    """Формирует отчет образовательной траектории в формате PDF."""
    pdf = FPDF(orientation="P", unit="mm", format="A4")
    pdf.set_margins(15, 15, 15)
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=15)

    font_path = _find_cyrillic_font()
    use_custom = False
    if font_path:
        try:
            pdf.add_font("CyrFont", "", font_path)
            pdf.set_font("CyrFont", size=14)
            use_custom = True
        except Exception as e:
            print(f"[PDF Font Warning]: {e}")
            pdf.set_font("Helvetica", size=12)
    else:
        pdf.set_font("Helvetica", size=12)

    def write_block(text: Any, line_h: float = 6.0):
        s = str(text or "").replace("—", "-").replace("•", "*")
        if not use_custom:
            s = s.encode("ascii", "ignore").decode("ascii")
        pdf.set_x(15)
        pdf.multi_cell(w=180, h=line_h, text=s)

    write_block("Навигатор профессий: Образовательная траектория (г. Новосибирск)", 8)
    pdf.ln(2)

    if use_custom:
        pdf.set_font("CyrFont", size=10)

    if signature and signature.strip():
        write_block(f"Ученик: {signature.strip()}", 6)

    subjects = user_profile.get("subjects") or "определены в ходе интервью"
    write_block(
        f"Профиль: {user_profile.get('grade', '9 класс')} | "
        f"Цель: {user_profile.get('target_level', 'Вуз / ССУЗ')} | "
        f"Предметы: {subjects}",
        6,
    )
    pdf.ln(2)
    write_block(f"Вывод ИИ-наставника: {roadmap_data.get('summary', '')}", 6)
    pdf.ln(4)

    if use_custom:
        pdf.set_font("CyrFont", size=12)
    write_block("Рекомендуемые профессии:", 7)
    if use_custom:
        pdf.set_font("CyrFont", size=10)

    for prof in roadmap_data.get("top_professions", []):
        mistakes = prof.get("typical_mistakes", "")
        if isinstance(mistakes, list):
            mistakes = "; ".join(mistakes)
        write_block(
            f"* {prof.get('title', '')} ({prof.get('match_percent', 0)}%)\n"
            f"  Аргументация: {prof.get('reason', '')}\n"
            f"  Экзамены: {prof.get('exams', '')}\n"
            f"  Ошибки абитуриентов: {mistakes}",
            5.5,
        )
        pdf.ln(2)

    pdf.ln(2)
    if use_custom:
        pdf.set_font("CyrFont", size=12)
    write_block("Пошаговый план развития:", 7)
    if use_custom:
        pdf.set_font("CyrFont", size=10)

    for idx, step in enumerate(roadmap_data.get("roadmap_steps", []), start=1):
        step_num = step.get("step_number", idx)
        url_line = f"\n   Сайт: {step.get('url')}" if step.get("url") else ""
        write_block(
            f"{step_num}. [{step.get('category', '')}] {step.get('title', '')} ({step.get('difficulty', '')})\n"
            f"   {step.get('description', '')}{url_line}",
            5.5,
        )
        pdf.ln(1.5)

    pdf.ln(4)
    if use_custom:
        pdf.set_font("CyrFont", size=8)
    write_block(DISCLAIMER_TEXT, 4.5)

    return bytes(pdf.output())
