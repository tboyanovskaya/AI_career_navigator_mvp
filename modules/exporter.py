import io
import os
from typing import Dict, Any

from docx import Document
from docx.shared import Pt, RGBColor, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn

from fpdf import FPDF

DISCLAIMER_TEXT = (
    "Примечание: данный маршрут носит рекомендательный характер и сформирован ИИ-помощником "
    "на основе ответов ученика. Окончательный выбор профессии, экзаменов и учебного заведения "
    "остаётся за учеником и его семьёй. Актуальные правила приёма уточняйте на официальных сайтах вузов и ссузов."
)

# Цветовая палитра (Сбер-изумруд + глубокий графит + мягкий фон)
HEX_BG_PAGE = "F4F7FA"       # Мягкий светло-голубой/серый фон страницы
HEX_HEADER_BG = "0F172A"     # Глубокий тёмно-синий/графитовый для шапки
HEX_PRIMARY = "059669"       # Изумрудный акцент (Сбер-стиль)
HEX_PRIMARY_LIGHT = "ECFDF5" # Нежно-мятная заливка для бейджей и плашек
HEX_CARD_BG = "FFFFFF"       # Белый фон карточек контента
HEX_BORDER = "CBD5E1"        # Светло-серая рамка

RGB_DARK = (30, 41, 59)      # Основной текст (#1E293B)
RGB_MUTED = (100, 116, 139)  # Второстепенный текст (#64748B)
RGB_PRIMARY = (5, 150, 105)  # Изумрудный (#059669)
RGB_HEADER = (15, 23, 42)    # Шапка (#0F172A)
RGB_BG_PAGE = (244, 247, 250)# Фон страницы (#F4F7FA)
RGB_MINT_BG = (236, 253, 245)# Нежно-мятный фон (#ECFDF5)
RGB_LINK = (2, 132, 199)     # Синий для ссылок (#0284C7)


def _find_logo_path() -> str:
    """Ищет файл логотипа logo.png в папке modules или корне проекта."""
    base_dir = os.path.dirname(__file__)
    candidates = [
        os.path.join(base_dir, "logo.png"),
        os.path.join(base_dir, "logo.jpg"),
        os.path.join(os.path.dirname(base_dir), "logo.png"),
        os.path.join(os.path.dirname(base_dir), "assets", "logo.png"),
    ]
    for path in candidates:
        if os.path.exists(path):
            return path
    return ""


# ==========================================
# ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ДЛЯ DOCX (XML)
# ==========================================

def _set_docx_page_background(doc: Document, hex_color: str):
    """Устанавливает цвет фона всей страницы в Word."""
    bg = parse_xml(f'<w:background {nsdecls("w")} w:color="{hex_color}"/>')
    doc.element.insert(0, bg)
    settings = doc.settings.element
    display_bg = parse_xml(f'<w:displayBackgroundShape {nsdecls("w")}/>')
    settings.append(display_bg)


def _set_cell_background(cell, hex_color: str):
    """Заливка ячейки таблицы в Word."""
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def _set_cell_margins(cell, top=140, bottom=140, left=200, right=200):
    """Внутренние отступы в ячейке Word (в dxa)."""
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement('w:tcMar')
    for m, val in [('top', top), ('bottom', bottom), ('left', left), ('right', right)]:
        node = OxmlElement(f'w:{m}')
        node.set(qn('w:w'), str(val))
        node.set(qn('w:type'), 'dxa')
        tcMar.append(node)
    tcPr.append(tcMar)


def _set_card_borders(cell, accent_hex: str = HEX_PRIMARY, border_hex: str = HEX_BORDER):
    """Создаёт стиль карточки: толстая цветная полоса слева и тонкая рамка вокруг."""
    tcPr = cell._tc.get_or_add_tcPr()
    tcBorders = parse_xml(
        f'<w:tcBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="4" w:space="0" w:color="{border_hex}"/>'
        f'<w:left w:val="single" w:sz="24" w:space="0" w:color="{accent_hex}"/>'
        f'<w:bottom w:val="single" w:sz="4" w:space="0" w:color="{border_hex}"/>'
        f'<w:right w:val="single" w:sz="4" w:space="0" w:color="{border_hex}"/>'
        f'</w:tcBorders>'
    )
    tcPr.append(tcBorders)


def _add_bottom_border_to_paragraph(paragraph, color_hex: str = HEX_PRIMARY):
    """Добавляет красивое цветное подчёркивание под заголовком раздела."""
    pPr = paragraph._p.get_or_add_pPr()
    pBdr = parse_xml(
        f'<w:pBdr {nsdecls("w")}>'
        f'<w:bottom w:val="single" w:sz="12" w:space="4" w:color="{color_hex}"/>'
        f'</w:pBdr>'
    )
    pPr.append(pBdr)


def _add_styled_run(p, text: str, size: float = 10.5, bold: bool = False,
                    italic: bool = False, underline: bool = False, color: tuple = RGB_DARK):
    run = p.add_run(text)
    run.font.name = "Arial"
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    run.underline = underline
    run.font.color.rgb = RGBColor(*color)
    return run


# ==========================================
# ГЕНЕРАЦИЯ DOCX
# ==========================================

def create_docx_bytes(roadmap_data: Dict[str, Any], user_profile: Dict[str, Any], signature: str = "") -> bytes:
    doc = Document()

    for section in doc.sections:
        section.top_margin = Inches(0.6)
        section.bottom_margin = Inches(0.6)
        section.left_margin = Inches(0.65)
        section.right_margin = Inches(0.65)

    _set_docx_page_background(doc, HEX_BG_PAGE)

    # 1. ЯРКАЯ ШАПКА ДОКУМЕНТА С ЛОГОТИПОМ В ПРАВОМ УГЛУ
    header_table = doc.add_table(rows=1, cols=2)
    header_table.autofit = False
    header_table.columns[0].width = Inches(5.8)
    header_table.columns[1].width = Inches(1.4)

    h_cell_left = header_table.cell(0, 0)
    h_cell_right = header_table.cell(0, 1)

    _set_cell_background(h_cell_left, HEX_HEADER_BG)
    _set_cell_background(h_cell_right, HEX_HEADER_BG)
    _set_cell_margins(h_cell_left, top=220, bottom=220, left=260, right=100)
    _set_cell_margins(h_cell_right, top=180, bottom=180, left=80, right=220)

    p_brand = h_cell_left.paragraphs[0]
    p_brand.paragraph_format.space_after = Pt(4)
    _add_styled_run(p_brand, "НАВИГАТОР ПРОФЕССИЙ • ТРАЕКТОРИЯ.ИИ", size=9.5, bold=True, color=(52, 211, 153))

    p_title = h_cell_left.add_paragraph()
    p_title.paragraph_format.space_after = Pt(6)
    _add_styled_run(p_title, "Персональная образовательная траектория", size=17, bold=True, color=(255, 255, 255))

    p_sub = h_cell_left.add_paragraph()
    p_sub.paragraph_format.space_after = Pt(0)
    _add_styled_run(p_sub, "г. Новосибирск • Индивидуальный маршрут развития", size=10, color=(203, 213, 225))

    # Логотип в правой ячейке шапки
    p_logo = h_cell_right.paragraphs[0]
    p_logo.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p_logo.paragraph_format.space_after = Pt(0)
    logo_path = _find_logo_path()
    if logo_path:
        try:
            run_logo = p_logo.add_run()
            run_logo.add_picture(logo_path, width=Inches(0.85))
        except Exception as e:
            print(f"[DOCX Logo Warning]: {e}")

    doc.add_paragraph().paragraph_format.space_after = Pt(4)

    # 2. ПЛАШКА ПРОФИЛЯ УЧЕНИКА
    prof_table = doc.add_table(rows=1, cols=1)
    prof_table.autofit = False
    prof_table.columns[0].width = Inches(7.2)
    p_cell = prof_table.cell(0, 0)
    _set_cell_background(p_cell, HEX_PRIMARY_LIGHT)
    _set_card_borders(p_cell, accent_hex=HEX_PRIMARY, border_hex="A7F3D0")
    _set_cell_margins(p_cell, top=140, bottom=140, left=200, right=200)

    p_info = p_cell.paragraphs[0]
    p_info.paragraph_format.space_after = Pt(3)
    if signature and signature.strip():
        _add_styled_run(p_info, "Ученик: ", size=10.5, bold=True, color=RGB_PRIMARY)
        _add_styled_run(p_info, f"{signature.strip()}    |    ", size=10.5, bold=True, color=RGB_DARK)

    _add_styled_run(p_info, "Класс: ", size=10.5, bold=True, color=RGB_PRIMARY)
    _add_styled_run(p_info, f"{user_profile.get('grade', '9 класс')}    |    ", size=10.5, color=RGB_DARK)
    _add_styled_run(p_info, "Цель: ", size=10.5, bold=True, color=RGB_PRIMARY)
    _add_styled_run(p_info, f"{user_profile.get('target_level', 'Вуз / ССУЗ')}", size=10.5, color=RGB_DARK)

    subjects = user_profile.get("subjects") or "определены в ходе интервью"
    p_subj = p_cell.add_paragraph()
    p_subj.paragraph_format.space_after = Pt(0)
    _add_styled_run(p_subj, "Опорные предметы: ", size=10.5, bold=True, color=RGB_PRIMARY)
    _add_styled_run(p_subj, str(subjects), size=10.5, color=RGB_DARK)

    # 3. РАЗДЕЛ 1: ВЫВОД ИИ-НАСТАВНИКА
    h1 = doc.add_paragraph()
    h1.paragraph_format.space_before = Pt(14)
    h1.paragraph_format.space_after = Pt(8)
    _add_styled_run(h1, "1. Вывод ИИ-наставника", size=13.5, bold=True, color=RGB_HEADER)
    _add_bottom_border_to_paragraph(h1, HEX_PRIMARY)

    sum_table = doc.add_table(rows=1, cols=1)
    sum_table.autofit = False
    sum_table.columns[0].width = Inches(7.2)
    s_cell = sum_table.cell(0, 0)
    _set_cell_background(s_cell, HEX_CARD_BG)
    _set_card_borders(s_cell, accent_hex=HEX_PRIMARY)
    _set_cell_margins(s_cell, top=150, bottom=150, left=200, right=200)

    p_sum = s_cell.paragraphs[0]
    p_sum.paragraph_format.line_spacing = 1.25
    p_sum.paragraph_format.space_after = Pt(0)
    _add_styled_run(p_sum, roadmap_data.get("summary", ""), size=10.5, color=RGB_DARK)

    # 4. РАЗДЕЛ 2: ПОДХОДЯЩИЕ ПРОФЕССИИ
    h2 = doc.add_paragraph()
    h2.paragraph_format.space_before = Pt(16)
    h2.paragraph_format.space_after = Pt(8)
    _add_styled_run(h2, "2. Рекомендуемые профессии", size=13.5, bold=True, color=RGB_HEADER)
    _add_bottom_border_to_paragraph(h2, HEX_PRIMARY)

    for prof in roadmap_data.get("top_professions", []):
        card = doc.add_table(rows=1, cols=1)
        card.autofit = False
        card.columns[0].width = Inches(7.2)
        c_cell = card.cell(0, 0)
        _set_cell_background(c_cell, HEX_CARD_BG)
        _set_card_borders(c_cell, accent_hex=HEX_PRIMARY)
        _set_cell_margins(c_cell, top=140, bottom=140, left=200, right=200)

        p_head = c_cell.paragraphs[0]
        p_head.paragraph_format.space_after = Pt(6)
        _add_styled_run(p_head, f"{prof.get('title', '')}  ", size=12, bold=True, color=RGB_HEADER)
        _add_styled_run(
            p_head,
            f"[Совпадение: {prof.get('match_percent', 0)}%]",
            size=10.5,
            bold=True,
            underline=True,
            color=RGB_PRIMARY,
        )

        p_reason = c_cell.add_paragraph()
        p_reason.paragraph_format.left_indent = Inches(0.15)
        p_reason.paragraph_format.space_after = Pt(4)
        p_reason.paragraph_format.line_spacing = 1.2
        _add_styled_run(p_reason, "• Почему подходит: ", size=10, bold=True, color=RGB_PRIMARY)
        _add_styled_run(p_reason, str(prof.get("reason", "")), size=10, color=RGB_DARK)

        p_exams = c_cell.add_paragraph()
        p_exams.paragraph_format.left_indent = Inches(0.15)
        p_exams.paragraph_format.space_after = Pt(4)
        _add_styled_run(p_exams, "• Экзамены для поступления: ", size=10, bold=True, color=RGB_PRIMARY)
        _add_styled_run(p_exams, str(prof.get("exams", "")), size=10, bold=True, color=RGB_DARK)

        mistakes = prof.get("typical_mistakes", "")
        if isinstance(mistakes, list):
            mistakes = "; ".join(mistakes)
        p_mist = c_cell.add_paragraph()
        p_mist.paragraph_format.left_indent = Inches(0.15)
        p_mist.paragraph_format.space_after = Pt(0)
        p_mist.paragraph_format.line_spacing = 1.2
        _add_styled_run(p_mist, "• На что обратить внимание (частые ошибки): ", size=10, bold=True, color=(180, 83, 9))
        _add_styled_run(p_mist, str(mistakes), size=10, color=RGB_DARK)

        sp = doc.add_paragraph()
        sp.paragraph_format.space_before = Pt(0)
        sp.paragraph_format.space_after = Pt(4)

    # 5. РАЗДЕЛ 3: ПОШАГОВЫЙ ПЛАН РАЗВИТИЯ
    h3 = doc.add_paragraph()
    h3.paragraph_format.space_before = Pt(12)
    h3.paragraph_format.space_after = Pt(8)
    _add_styled_run(h3, "3. Пошаговый план развития (Новосибирск и онлайн)", size=13.5, bold=True, color=RGB_HEADER)
    _add_bottom_border_to_paragraph(h3, HEX_PRIMARY)

    for idx, step in enumerate(roadmap_data.get("roadmap_steps", []), start=1):
        step_num = step.get("step_number", idx)
        s_card = doc.add_table(rows=1, cols=1)
        s_card.autofit = False
        s_card.columns[0].width = Inches(7.2)
        sc_cell = s_card.cell(0, 0)
        _set_cell_background(sc_cell, HEX_CARD_BG)
        _set_card_borders(sc_cell, accent_hex="0284C7")
        _set_cell_margins(sc_cell, top=130, bottom=130, left=200, right=200)

        p_st_head = sc_cell.paragraphs[0]
        p_st_head.paragraph_format.space_after = Pt(4)
        _add_styled_run(p_st_head, f"ШАГ {step_num}  ", size=10.5, bold=True, underline=True, color=(2, 132, 199))
        _add_styled_run(p_st_head, f"[{step.get('category', '')}] ", size=10, bold=True, color=RGB_PRIMARY)
        _add_styled_run(p_st_head, f"{step.get('title', '')} ", size=11, bold=True, color=RGB_HEADER)
        if step.get("difficulty"):
            _add_styled_run(p_st_head, f"({step.get('difficulty')})", size=9.5, italic=True, color=RGB_MUTED)

        p_desc = sc_cell.add_paragraph()
        p_desc.paragraph_format.left_indent = Inches(0.15)
        p_desc.paragraph_format.space_after = Pt(3 if step.get("url") else 0)
        p_desc.paragraph_format.line_spacing = 1.2
        _add_styled_run(p_desc, "• ", size=10, bold=True, color=(2, 132, 199))
        _add_styled_run(p_desc, str(step.get("description", "")), size=10, color=RGB_DARK)

        if step.get("url"):
            p_url = sc_cell.add_paragraph()
            p_url.paragraph_format.left_indent = Inches(0.15)
            p_url.paragraph_format.space_after = Pt(0)
            _add_styled_run(p_url, "• Ресурс: ", size=9.5, bold=True, color=RGB_MUTED)
            _add_styled_run(p_url, str(step.get("url")), size=9.5, underline=True, color=RGB_LINK)

        sp2 = doc.add_paragraph()
        sp2.paragraph_format.space_before = Pt(0)
        sp2.paragraph_format.space_after = Pt(4)

    # 6. ДИСКЛЕЙМЕР
    p_disc = doc.add_paragraph()
    p_disc.paragraph_format.space_before = Pt(10)
    p_disc.paragraph_format.line_spacing = 1.15
    _add_styled_run(p_disc, DISCLAIMER_TEXT, size=8.5, italic=True, color=RGB_MUTED)

    buffer = io.BytesIO()
    doc.save(buffer)
    buffer.seek(0)
    return buffer.getvalue()


# ==========================================
# ВСПОМОГАТЕЛЬНЫЙ КЛАСС И ФУНКЦИИ ДЛЯ PDF
# ==========================================

def _find_cyrillic_font() -> str:
    candidates = [
        os.path.join(os.path.dirname(__file__), "arial.ttf"),
        "DejaVuSans.ttf",
        r"C:\Windows\Fonts\arial.ttf",
        r"C:\Windows\Fonts\tahoma.ttf",
        r"C:\Windows\Fonts\DejaVuSans.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/System/Library/Fonts/Supplemental/Arial Unicode.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            return path
    return ""


class TrajectoryPDF(FPDF):
    def __init__(self, use_custom_font: bool = False):
        super().__init__(orientation="P", unit="mm", format="A4")
        self.use_custom_font = use_custom_font

    def header(self):
        self.set_fill_color(*RGB_BG_PAGE)
        self.rect(0, 0, 210, 297, style="F")
        if self.page_no() > 1:
            self.set_fill_color(*RGB_PRIMARY)
            self.rect(0, 0, 210, 3, style="F")

    def footer(self):
        self.set_y(-11)
        font_family = "CyrFont" if self.use_custom_font else "Helvetica"
        self.set_font(font_family, size=8)
        self.set_text_color(*RGB_MUTED)
        self.cell(
            0,
            6,
            f"Траектория.ИИ • Навигатор профессий (г. Новосибирск)   |   Стр. {self.page_no()}",
            align="C",
        )


def create_pdf_bytes(roadmap_data: Dict[str, Any], user_profile: Dict[str, Any], signature: str = "") -> bytes:
    font_path = _find_cyrillic_font()
    use_custom = False
    pdf = TrajectoryPDF(use_custom_font=False)
    pdf.set_margins(15, 14, 15)
    pdf.set_auto_page_break(auto=True, margin=16)

    if font_path:
        try:
            pdf.add_font("CyrFont", "", font_path)
            pdf.add_font("CyrFont", "B", font_path)
            pdf.add_font("CyrFont", "I", font_path)
            pdf.use_custom_font = True
            use_custom = True
        except Exception as e:
            print(f"[PDF Font Warning]: {e}")

    font_family = "CyrFont" if use_custom else "Helvetica"

    def clean_txt(text: Any) -> str:
        s = str(text or "").replace("—", "-")
        if not use_custom:
            s = s.encode("ascii", "ignore").decode("ascii")
        return s

    def draw_section_title(title: str):
        if pdf.get_y() > 255:
            pdf.add_page()
        pdf.ln(3)
        pdf.set_font(font_family, style="B", size=13)
        pdf.set_text_color(*RGB_HEADER)
        pdf.set_x(15)
        pdf.cell(180, 8, clean_txt(title), new_x="LMARGIN", new_y="NEXT")
        y_line = pdf.get_y()
        pdf.set_draw_color(*RGB_PRIMARY)
        pdf.set_line_width(0.7)
        pdf.line(15, y_line, 195, y_line)
        pdf.ln(3.5)

    def draw_card(lines: list, accent_color: tuple = RGB_PRIMARY, bg_color: tuple = (255, 255, 255)):
        est_height = 6
        for text, style, size, _, indent in lines:
            pdf.set_font(font_family, style=style, size=size)
            usable_w = 172 - indent
            str_w = pdf.get_string_width(clean_txt(text))
            n_lines = max(1, int(str_w / usable_w) + 1 + clean_txt(text).count("\n"))
            est_height += n_lines * (size * 0.48 + 1.2)

        if pdf.get_y() + est_height > 278:
            pdf.add_page()

        start_y = pdf.get_y()
        total_h = 4.0
        prepared_blocks = []

        for text, style, size, color, indent in lines:
            pdf.set_font(font_family, style=style, size=size)
            line_h = size * 0.45 + 1.3
            usable_w = 172 - indent
            wrapped = pdf.multi_cell(
                w=usable_w,
                h=line_h,
                text=clean_txt(text),
                split_only=True,
            )
            if not wrapped:
                wrapped = [""]
            prepared_blocks.append((wrapped, style, size, color, indent, line_h))
            total_h += len(wrapped) * line_h + 1.0

        total_h += 2.5

        pdf.set_fill_color(*bg_color)
        pdf.set_draw_color(203, 213, 225)
        pdf.set_line_width(0.25)
        pdf.rect(15, start_y, 180, total_h, style="FD")

        pdf.set_fill_color(*accent_color)
        pdf.rect(15, start_y, 2.2, total_h, style="F")

        curr_y = start_y + 3.0
        for wrapped, style, size, color, indent, line_h in prepared_blocks:
            pdf.set_font(font_family, style=style, size=size)
            pdf.set_text_color(*color)
            for w_line in wrapped:
                pdf.set_xy(20 + indent, curr_y)
                pdf.cell(172 - indent, line_h, w_line)
                curr_y += line_h
            curr_y += 1.0

        pdf.set_y(start_y + total_h + 3.0)

    pdf.add_page()

    # 1. КОНТРАСТНАЯ ШАПКА НА ПЕРВОЙ СТРАНИЦЕ С ЛОГОТИПОМ В ПРАВОМ УГЛУ
    pdf.set_fill_color(*RGB_HEADER)
    pdf.rect(15, 14, 180, 32, style="F")
    pdf.set_fill_color(*RGB_PRIMARY)
    pdf.rect(15, 44.5, 180, 1.5, style="F")

    pdf.set_xy(21, 18)
    pdf.set_font(font_family, style="B", size=9)
    pdf.set_text_color(52, 211, 153)
    pdf.cell(140, 5, clean_txt("НАВИГАТОР ПРОФЕССИЙ  •  ТРАЕКТОРИЯ.ИИ"))

    pdf.set_xy(21, 24.5)
    pdf.set_font(font_family, style="B", size=15.5)
    pdf.set_text_color(255, 255, 255)
    pdf.cell(140, 8, clean_txt("Персональная образовательная траектория"))

    pdf.set_xy(21, 34.5)
    pdf.set_font(font_family, size=9.8)
    pdf.set_text_color(203, 213, 225)
    pdf.cell(140, 6, clean_txt("г. Новосибирск  •  Индивидуальный маршрут развития ученика"))

    # Отрисовка логотипа в правом углу шапки PDF
    logo_path = _find_logo_path()
    if logo_path:
        try:
            pdf.image(logo_path, x=167, y=18.5, w=22, h=22)
        except Exception as e:
            print(f"[PDF Logo Warning]: {e}")

    pdf.set_y(50)

    # 2. ПЛАШКА ПРОФИЛЯ УЧЕНИКА
    subjects = user_profile.get("subjects") or "определены в ходе интервью"
    profile_lines = []

    if signature and signature.strip():
        profile_lines.append((f"Ученик: {signature.strip()}", "B", 10.5, RGB_HEADER, 0))

    profile_lines.append((
        f"Класс: {user_profile.get('grade', '9 класс')}   |   "
        f"Цель: {user_profile.get('target_level', 'Вуз / ССУЗ')}",
        "B", 10, RGB_PRIMARY, 0
    ))
    profile_lines.append((f"Опорные предметы: {subjects}", "", 10, RGB_DARK, 0))
    draw_card(profile_lines, accent_color=RGB_PRIMARY, bg_color=RGB_MINT_BG)

    # 3. РАЗДЕЛ 1: ВЫВОД ИИ-НАСТАВНИКА
    draw_section_title("1. Вывод ИИ-наставника")
    draw_card(
        [(roadmap_data.get("summary", ""), "", 10, RGB_DARK, 0)],
        accent_color=RGB_PRIMARY
    )

    # 4. РАЗДЕЛ 2: РЕКОМЕНДУЕМЫЕ ПРОФЕССИИ
    draw_section_title("2. Рекомендуемые профессии")

    for prof in roadmap_data.get("top_professions", []):
        mistakes = prof.get("typical_mistakes", "")
        if isinstance(mistakes, list):
            mistakes = "; ".join(mistakes)

        prof_lines = [
            (
                f"{prof.get('title', '')}   [Совпадение: {prof.get('match_percent', 0)}%]",
                "BU", 11.5, RGB_HEADER, 0
            ),
            (f"• Почему подходит: {prof.get('reason', '')}", "", 9.8, RGB_DARK, 2),
            (f"• Экзамены: {prof.get('exams', '')}", "B", 9.8, RGB_PRIMARY, 2),
            (f"• Частые ошибки абитуриентов: {mistakes}", "", 9.5, (146, 64, 14), 2),
        ]
        draw_card(prof_lines, accent_color=RGB_PRIMARY)

    # 5. РАЗДЕЛ 3: ПОШАГОВЫЙ ПЛАН РАЗВИТИЯ
    draw_section_title("3. Пошаговый план развития (Новосибирск и онлайн)")

    for idx, step in enumerate(roadmap_data.get("roadmap_steps", []), start=1):
        step_num = step.get("step_number", idx)
        diff = f" ({step.get('difficulty')})" if step.get("difficulty") else ""

        step_lines = [
            (
                f"ШАГ {step_num}  •  [{step.get('category', '')}] {step.get('title', '')}{diff}",
                "BU", 10.8, RGB_HEADER, 0
            ),
            (f"• {step.get('description', '')}", "", 9.8, RGB_DARK, 2),
        ]

        if step.get("url"):
            step_lines.append((f"• Сайт / ресурс: {step.get('url')}", "U", 9.2, RGB_LINK, 2))

        draw_card(step_lines, accent_color=RGB_LINK)

    # 6. ДИСКЛЕЙМЕР
    pdf.ln(2)
    if pdf.get_y() > 265:
        pdf.add_page()

    pdf.set_font(font_family, style="I", size=8)
    pdf.set_text_color(*RGB_MUTED)
    pdf.set_x(15)
    pdf.multi_cell(w=180, h=4.2, text=clean_txt(DISCLAIMER_TEXT))

    return bytes(pdf.output())