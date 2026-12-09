import json
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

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

st.set_page_config(
    page_title="Траектория.ИИ — Навигатор профессий (Новосибирск)",
    page_icon="🧭",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Продакшн CSS: скрываем системные элементы Streamlit + добавляем стильные карточки, таймлайн и бейджи
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    }

    /* Скрытие только кнопки Deploy и футера Streamlit */
    .stDeployButton, #MainMenu, footer {
    display: none !important;
    visibility: hidden !important;
    }


    .stApp {
        background: linear-gradient(180deg, #EEF2FF 0%, #F8FAFC 32%, #F8FAFC 100%);
        color: #0F172A;
    }

    section[data-testid="stSidebar"] {
        background-color: #FFFFFF;
        border-right: 1px solid #E2E8F0;
    }

    /* Статус-плашка в сайдбаре */
    .status-pill {
        display: inline-flex;
        align-items: center;
        gap: 8px;
        background: #ECFDF5;
        border: 1px solid #A7F3D0;
        color: #065F46;
        padding: 6px 12px;
        border-radius: 999px;
        font-size: 12px;
        font-weight: 600;
        margin-bottom: 12px;
    }
    .status-dot {
        width: 8px;
        height: 8px;
        background-color: #10B981;
        border-radius: 50%;
        box-shadow: 0 0 0 3px rgba(16, 185, 129, 0.25);
    }

    /* Градиентная шапка */
    .hero-box {
        background: linear-gradient(135deg, #1D4ED8 0%, #4F46E5 55%, #0284C7 100%);
        border-radius: 22px;
        padding: 26px 32px;
        color: #FFFFFF;
        margin-bottom: 22px;
        box-shadow: 0 14px 32px rgba(37, 99, 235, 0.2);
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 24px;
    }
    .hero-tag {
        display: inline-block;
        background: rgba(255, 255, 255, 0.18);
        padding: 5px 14px;
        border-radius: 999px;
        font-size: 12px;
        font-weight: 600;
        letter-spacing: 0.4px;
        margin-bottom: 10px;
    }
    .hero-h1 {
        font-size: 28px;
        font-weight: 800;
        margin: 0 0 8px 0;
        line-height: 1.2;
        color: #FFFFFF;
    }
    .hero-p {
        font-size: 15px;
        margin: 0;
        color: rgba(255, 255, 255, 0.92);
        max-width: 660px;
        line-height: 1.5;
    }

    /* Карточки-метрики (KPI) */
    .kpi-card {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 16px;
        padding: 16px 18px;
        box-shadow: 0 4px 14px rgba(15, 23, 42, 0.03);
        height: 100%;
    }
    .kpi-label {
        font-size: 12px;
        font-weight: 600;
        color: #64748B;
        text-transform: uppercase;
        letter-spacing: 0.4px;
        margin-bottom: 6px;
    }
    .kpi-value {
        font-size: 20px;
        font-weight: 700;
        color: #0F172A;
        line-height: 1.3;
    }
    .kpi-sub {
        font-size: 12px;
        color: #2563EB;
        font-weight: 500;
        margin-top: 4px;
    }

    /* Визуальный таймлайн (дорожная карта) */
    .timeline-item {
        position: relative;
        padding-left: 28px;
        padding-bottom: 18px;
        border-left: 3px solid #CBD5E1;
        margin-left: 10px;
    }
    .timeline-item:last-child {
        border-left-color: transparent;
        padding-bottom: 0;
    }
    .timeline-dot {
        position: absolute;
        left: -10px;
        top: 4px;
        width: 17px;
        height: 17px;
        border-radius: 50%;
        background: #2563EB;
        border: 3px solid #DBEAFE;
    }
    .timeline-card {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 16px;
        padding: 16px 20px;
        box-shadow: 0 4px 14px rgba(15, 23, 42, 0.03);
    }

    /* Цветные бейджи категорий */
    .badge-free {
        background: #DCFCE7;
        color: #166534;
        padding: 3px 10px;
        border-radius: 999px;
        font-size: 12px;
        font-weight: 600;
    }
    .badge-olymp {
        background: #F3E8FF;
        color: #6B21A8;
        padding: 3px 10px;
        border-radius: 999px;
        font-size: 12px;
        font-weight: 600;
    }
    .badge-edu {
        background: #DBEAFE;
        color: #1E40AF;
        padding: 3px 10px;
        border-radius: 999px;
        font-size: 12px;
        font-weight: 600;
    }
    .badge-diff {
        background: #F1F5F9;
        color: #475569;
        padding: 3px 10px;
        border-radius: 999px;
        font-size: 12px;
        font-weight: 500;
    }

    /* Карточки каталога Новосибирска */
    .catalog-card {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 16px;
        padding: 18px;
        margin-bottom: 14px;
        box-shadow: 0 4px 14px rgba(15, 23, 42, 0.03);
    }
    .catalog-link {
        display: inline-block;
        margin-top: 10px;
        color: #2563EB !important;
        font-weight: 600;
        font-size: 13px;
        text-decoration: none;
    }
    .catalog-link:hover {
        text-decoration: underline;
    }

    /* Контейнеры с рамкой */
    [data-testid="stVerticalBlockBorderWrapper"] {
        background-color: #FFFFFF;
        border: 1px solid #E2E8F0 !important;
        border-radius: 18px !important;
        box-shadow: 0 4px 20px rgba(15, 23, 42, 0.03);
    }

    /* Кнопки */
    .stButton > button[kind="primary"] {
        background: linear-gradient(90deg, #2563EB 0%, #4F46E5 100%);
        color: #FFFFFF;
        border: none;
        border-radius: 12px;
        font-weight: 600;
        padding: 0.65rem 1.2rem;
        box-shadow: 0 6px 18px rgba(37, 99, 235, 0.25);
    }
    .stButton > button[kind="secondary"], .stDownloadButton > button {
        background-color: #FFFFFF;
        color: #1E293B;
        border: 1px solid #CBD5E1;
        border-radius: 12px;
        font-weight: 500;
    }
    .stButton > button[kind="secondary"]:hover, .stDownloadButton > button:hover {
        border-color: #2563EB;
        color: #2563EB;
    }

    /* Вкладки */
    .stTabs [data-baseweb="tab-list"] {
        gap: 6px;
        background-color: #E2E8F0;
        padding: 5px;
        border-radius: 14px;
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 10px;
        padding: 8px 16px;
        color: #475569;
        font-weight: 600;
    }
    .stTabs [aria-selected="true"] {
        background-color: #FFFFFF !important;
        color: #2563EB !important;
        box-shadow: 0 2px 8px rgba(15, 23, 42, 0.08);
    }

    [data-testid="stChatMessage"] {
        background-color: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 16px;
        box-shadow: 0 2px 10px rgba(15, 23, 42, 0.03);
    }
    </style>
    """,
    unsafe_allow_html=True,
)

MAX_REQUESTS_PER_SESSION = 20


@st.cache_data
def load_catalog():
    try:
        with open("data/catalog_nsk.json", "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []


def get_category_badge(category: str) -> str:
    cat_lower = (category or "").lower()
    if "бесплат" in cat_lower or "курс" in cat_lower or "кружок" in cat_lower or "технопарк" in cat_lower:
        return f'<span class="badge-free">🟢 {category}</span>'
    if "олимпиад" in cat_lower:
        return f'<span class="badge-olymp">🟣 {category}</span>'
    return f'<span class="badge-edu">🔵 {category}</span>'


def get_student_archetype(skills: dict) -> tuple[str, str]:
    if not skills:
        return "Исследователь будущего", "Универсальный профиль"
    top_skill = max(skills, key=skills.get)
    mapping = {
        "IT и данные": ("Архитектор цифровых систем", "Аналитика, код и алгоритмы"),
        "Инженерия и техника": ("Инженер-изобретатель", "Робототехника и проектирование"),
        "Естественные науки и биомед": ("Биотех-новатор", "Медицина, химия и исследования"),
        "Экономика и управление": ("Лидер проектов и продуктов", "Стратегия, аналитика и команда"),
        "Гуманитарные науки и дизайн": ("Креативный проектировщик", "Дизайн, коммуникации и смыслы"),
    }
    return mapping.get(top_skill, ("Исследователь будущего", top_skill))


catalog_data = load_catalog()
agent = CareerAgent()

query_sid = st.query_params.get("session_id")
if query_sid and get_session(query_sid):
    session_id = query_sid
else:
    session_id = create_session()
    st.query_params["session_id"] = session_id

session_data = get_session(session_id)
user_profile = session_data["user_profile"]
chat_history = session_data["chat_history"]
roadmap_data = session_data["roadmap_data"]
req_count = session_data["request_count"]


def process_user_message(text_to_send: str):
    allowed, _ = check_and_increment_limit(session_id, MAX_REQUESTS_PER_SESSION)
    if not allowed:
        st.error("Достигнут лимит запросов в одной сессии. Нажми кнопку формирования траектории ниже.")
        return
    chat_history.append({"role": "user", "content": text_to_send})
    with st.spinner("GigaChat анализирует ответ и подбирает следующий вопрос..."):
        reply = agent.chat_step(chat_history, user_profile)
    chat_history.append({"role": "assistant", "content": reply})
    save_session(session_id, user_profile, chat_history, roadmap_data)
    st.rerun()


# Боковая панель
with st.sidebar:
    st.markdown("## 🧭 Траектория.ИИ")
    st.markdown(
        '<span class="status-pill"><span class="status-dot"></span> GigaChat API · Новосибирск</span>',
        unsafe_allow_html=True,
    )

    view_mode = st.radio(
        "Режим кабинета:",
        ["🎒 Кабинет ученика", "👨‍👩‍👧 Режим родителя / педагога"],
        help="Переключатель: интерактивный режим для школьника или сводка и экзамены для родителей.",
    )

    st.divider()
    st.subheader("1. Твой профиль")
    grade_options = ["8 класс", "9 класс", "10 класс", "11 класс"]
    saved_grade = user_profile.get("grade", "9 класс")
    grade = st.selectbox(
        "Класс обучения",
        grade_options,
        index=grade_options.index(saved_grade) if saved_grade in grade_options else 1,
    )

    level_options = ["Вуз", "ССУЗ (Колледж)", "Пока не определился"]
    saved_level = user_profile.get("target_level", "Вуз")
    target_level = st.selectbox(
        "Куда планируешь поступать",
        level_options,
        index=level_options.index(saved_level) if saved_level in level_options else 0,
    )

    subjects = st.text_input(
        "Любимые предметы",
        value=user_profile.get("subjects", ""),
    )

    budget_options = [
        "Только бесплатные курсы и бюджет",
        "Бесплатные + платные программы",
    ]
    saved_budget = user_profile.get("budget", budget_options[0])
    budget = st.selectbox(
        "Формат обучения",
        budget_options,
        index=budget_options.index(saved_budget) if saved_budget in budget_options else 0,
    )

    st.subheader("2. Портфолио и оценки")
    uploaded_file = st.file_uploader(
        "Загрузи грамоты или оценки (PDF, DOCX, TXT)",
        type=["pdf", "docx", "txt"],
    )
    if uploaded_file is not None:
        parsed_text = extract_text_from_file(uploaded_file)
        user_profile["portfolio_text"] = parsed_text
        st.success(f"Файл «{uploaded_file.name}» добавлен ({len(parsed_text)} симв.)")

    user_profile.update({
        "grade": grade,
        "target_level": target_level,
        "subjects": subjects,
        "budget": budget,
    })
    save_session(session_id, user_profile, chat_history, roadmap_data)

    st.divider()
    st.caption(f"Код сессии: {session_id}")
    st.progress(min(req_count / MAX_REQUESTS_PER_SESSION, 1.0))
    st.caption(f"Запросов к ИИ: {req_count} из {MAX_REQUESTS_PER_SESSION}")

    global_stats = get_global_stats()
    st.caption(f"Построено маршрутов: {global_stats['total_sessions']}")

# Градиентная шапка с иллюстрацией
st.markdown(
    """
    <div class="hero-box">
        <div>
            <div class="hero-tag">✨ ИИ-НАВИГАТОР ДЛЯ ШКОЛЬНИКОВ · НОВОСИБИРСК</div>
            <div class="hero-h1">Траектория.ИИ — твой маршрут в профессию</div>
            <div class="hero-p">
                Пройди короткое интервью с ИИ-наставником, загрузи свои достижения и получи персональный план:
                подходящие профессии, бесплатные кружки, олимпиады и вузы/колледжи Новосибирска.
            </div>
        </div>
        <div style="flex-shrink: 0;">
            <svg width="110" height="110" viewBox="0 0 120 120" fill="none" xmlns="http://www.w3.org/2000/svg">
                <circle cx="60" cy="60" r="54" fill="white" fill-opacity="0.14"/>
                <circle cx="60" cy="60" r="40" fill="white" fill-opacity="0.22"/>
                <path d="M60 28L70 50L92 60L70 70L60 92L50 70L28 60L50 50L60 28Z" fill="white"/>
                <circle cx="60" cy="60" r="7" fill="#2563EB"/>
            </svg>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

if view_mode == "👨‍👩‍👧 Режим родителя / педагога":
    st.info(
        "**Режим для родителей и педагогов:** здесь собрана понятная аргументация выбора, "
        "список экзаменов ЕГЭ/ОГЭ и проверенные бесплатные кружки и вузы Новосибирска."
    )
    if not roadmap_data:
        st.warning("Траектория еще не сформирована. Переключитесь в «Кабинет ученика» и ответьте на 4 вопроса ИИ.")
    else:
        top_profs = roadmap_data.get("top_professions", [])
        best_match = top_profs[0].get("match_percent", 85) if top_profs else 85
        archetype_title, archetype_sub = get_student_archetype(roadmap_data.get("skills_radar", {}))

        c1, c2, c3, c4 = st.columns(4)
        c1.markdown(
            f'<div class="kpi-card"><div class="kpi-label">Профиль ученика</div>'
            f'<div class="kpi-value">{archetype_title}</div>'
            f'<div class="kpi-sub">{archetype_sub}</div></div>',
            unsafe_allow_html=True,
        )
        c2.markdown(
            f'<div class="kpi-card"><div class="kpi-label">Совпадение</div>'
            f'<div class="kpi-value">{best_match}%</div>'
            f'<div class="kpi-sub">По топ-профессии</div></div>',
            unsafe_allow_html=True,
        )
        c3.markdown(
            f'<div class="kpi-card"><div class="kpi-label">Шагов в плане</div>'
            f'<div class="kpi-value">{len(roadmap_data.get("roadmap_steps", []))} этапов</div>'
            f'<div class="kpi-sub">Цель: {target_level}</div></div>',
            unsafe_allow_html=True,
        )
        c4.markdown(
            f'<div class="kpi-card"><div class="kpi-label">Локация базы</div>'
            f'<div class="kpi-value">Новосибирск</div>'
            f'<div class="kpi-sub">{len(catalog_data)} проверенных программ</div></div>',
            unsafe_allow_html=True,
        )

        st.markdown("### Почему ИИ рекомендует это направление")
        with st.container(border=True):
            st.write(roadmap_data.get("summary", ""))

        st.markdown("### Образовательный маршрут (Новосибирск)")
        for step in roadmap_data.get("roadmap_steps", []):
            badge_html = get_category_badge(step.get("category", ""))
            st.markdown(
                f"""
                <div class="timeline-item">
                    <div class="timeline-dot"></div>
                    <div class="timeline-card">
                        <div style="font-weight:700; margin-bottom:6px;">
                            Шаг {step.get('step_number')}. {step.get('title')}
                        </div>
                        <div style="margin-bottom:8px;">{badge_html} <span class="badge-diff">{step.get('difficulty')}</span></div>
                        <div style="color:#334155;">{step.get('description', '')}</div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
else:
    tab_chat, tab_plan, tab_export, tab_catalog = st.tabs([
        "💬 1. Интервью с наставником",
        "🗺️ 2. Твоя траектория и редактор",
        "📤 3. Скачать отчет и ссылка",
        "🏛️ 4. База знаний НСК",
    ])

    # ВКЛАДКА 1: ДИАЛОГ С ИИ + БЫСТРЫЕ ПОДСКАЗКИ
    with tab_chat:
        if not chat_history:
            subj_text = f"и тебе нравятся **{subjects}**" if subjects.strip() else "и мы вместе подберем подходящее направление"
            welcome_msg = (
                f"Привет! Я твой ИИ-наставник по выбору профессии в Новосибирске. "
                f"Вижу, что ты учишься в **{grade}** {subj_text}. "
                f"Расскажи, чем ты любишь заниматься в свободное время и какие задачи приносят больше всего удовольствия?"
            )
            chat_history.append({"role": "assistant", "content": welcome_msg})
            save_session(session_id, user_profile, chat_history, roadmap_data)

        user_answers = len([m for m in chat_history if m["role"] == "user"])
        target_answers = 4
        col_prog1, col_prog2 = st.columns([3.5, 1])
        with col_prog1:
            st.progress(min(user_answers / target_answers, 1.0))
        with col_prog2:
            st.caption(f"Ответов дано: {min(user_answers, target_answers)} из {target_answers}")
            
        for msg in chat_history:
            with st.chat_message(msg["role"]):
                st.write(msg["content"])

        # Кнопки быстрых ответов-подсказок (Quick Replies)
        if user_answers < 4:
            st.caption("💡 Быстрый ответ в один клик (или напиши свой вариант ниже):")
            q_col1, q_col2, q_col3 = st.columns(3)
            if user_answers == 0:
                if q_col1.button("💻 Люблю кодить и решать сложные задачи", use_container_width=True):
                    process_user_message("Люблю программировать, разбираться в алгоритмах и решать сложные логические задачи.")
                if q_col2.button("🔬 Интересна биология, химия и медицина", use_container_width=True):
                    process_user_message("Мне очень нравятся биология, химия и исследования, хочу помогать людям или заниматься наукой.")
                if q_col3.button("🎨 Люблю дизайн, творчество и работу в команде", use_container_width=True):
                    process_user_message("Мне нравится придумывать визуальные проекты, дизайн и организовывать работу в команде.")
            else:
                if q_col1.button("🏆 Хочу участвовать в олимпиадах и проектах", use_container_width=True):
                    process_user_message("Хочу попробовать силы в олимпиадах и командных проектах, чтобы получить опыт и льготы при поступлении.")
                if q_col2.button("🛠️ Предпочитаю практику и реальные задачи", use_container_width=True):
                    process_user_message("Мне больше нравится делать что-то руками и на практике, чем просто учить теорию по учебникам.")
                if q_col3.button("🎯 Готов к углубленной подготовке к экзаменам", use_container_width=True):
                    process_user_message("Я готов системно готовиться к экзаменам и ходить на бесплатные профильные курсы в Новосибирске.")

        user_msg = st.chat_input("Напиши свой ответ здесь...")
        if user_msg:
            process_user_message(user_msg)

        st.divider()
        col_btn1, col_btn2 = st.columns([2.2, 1])
        with col_btn1:
            if st.button("🚀 Сформировать персональную траекторию", type="primary", use_container_width=True):
                allowed, _ = check_and_increment_limit(session_id, MAX_REQUESTS_PER_SESSION)
                if not allowed:
                    st.error("Лимит запросов исчерпан.")
                else:
                    with st.spinner("Подбираем профессии, бесплатные кружки и вузы Новосибирска..."):
                        roadmap_data = agent.generate_roadmap(chat_history, user_profile, catalog_data)
                        save_session(session_id, user_profile, chat_history, roadmap_data)
                    st.success("Готово! Перейди во вкладку «🗺️ 2. Твоя траектория и редактор».")
        with col_btn2:
            if st.button("🔄 Начать заново", use_container_width=True):
                new_sid = create_session()
                st.query_params["session_id"] = new_sid
                st.rerun()

    # ВКЛАДКА 2: ТРАЕКТОРИЯ, КАРТОЧКИ-МЕТРИКИ И ТАЙМЛАЙН
    with tab_plan:
        if not roadmap_data:
            st.info("Сначала ответь на 3–4 вопроса во вкладке «💬 1. Интервью с наставником» и нажми «Сформировать персональную траекторию».")
        else:
            top_profs = roadmap_data.get("top_professions", [])
            best_match = top_profs[0].get("match_percent", 85) if top_profs else 85
            archetype_title, archetype_sub = get_student_archetype(roadmap_data.get("skills_radar", {}))

            c1, c2, c3, c4 = st.columns(4)
            c1.markdown(
                f'<div class="kpi-card"><div class="kpi-label">Твой архетип</div>'
                f'<div class="kpi-value">{archetype_title}</div>'
                f'<div class="kpi-sub">{archetype_sub}</div></div>',
                unsafe_allow_html=True,
            )
            c2.markdown(
                f'<div class="kpi-card"><div class="kpi-label">Топ-совпадение</div>'
                f'<div class="kpi-value">{best_match}%</div>'
                f'<div class="kpi-sub">{top_profs[0].get("title", "")[:26] if top_profs else ""}</div></div>',
                unsafe_allow_html=True,
            )
            c3.markdown(
                f'<div class="kpi-card"><div class="kpi-label">Маршрут</div>'
                f'<div class="kpi-value">{len(roadmap_data.get("roadmap_steps", []))} шагов</div>'
                f'<div class="kpi-sub">Цель: {target_level}</div></div>',
                unsafe_allow_html=True,
            )
            c4.markdown(
                f'<div class="kpi-card"><div class="kpi-label">Регион пилота</div>'
                f'<div class="kpi-value">Новосибирск</div>'
                f'<div class="kpi-sub">{budget[:24]}</div></div>',
                unsafe_allow_html=True,
            )

            st.markdown("<br>", unsafe_allow_html=True)
            col_sum, col_chart = st.columns([1.25, 1])
            with col_sum:
                st.subheader("Главный вывод ИИ-наставника")
                with st.container(border=True):
                    st.write(roadmap_data.get("summary", ""))
                st.subheader("Топ-3 подходящих профессии")
                for prof in top_profs:
                    with st.container(border=True):
                        st.markdown(f"#### 🎯 {prof.get('title')} — :blue[совпадение {prof.get('match_percent')}%]")
                        st.write(f"Почему подходит: {prof.get('reason')}")
                        st.write(f"Что сдавать: {prof.get('exams')}")
                        st.warning(f"На что обратить внимание: {prof.get('typical_mistakes')}")
            with col_chart:
                st.subheader("Карта твоих склонностей")
                skills = roadmap_data.get("skills_radar", {})
                if skills:
                    categories = list(skills.keys())
                    values = list(skills.values())
                    fig = go.Figure(
                        data=go.Scatterpolar(
                            r=values + [values[0]],
                            theta=categories + [categories[0]],
                            fill="toself",
                            fillcolor="rgba(37, 99, 235, 0.18)",
                            line=dict(color="#2563EB", width=2.5),
                            name="Профиль склонностей",
                        )
                    )
                    fig.update_layout(
                        paper_bgcolor="#FFFFFF",
                        plot_bgcolor="#FFFFFF",
                        font=dict(color="#1E293B", size=12),
                        polar=dict(
                            bgcolor="#F8FAFC",
                            radialaxis=dict(
                                visible=True,
                                range=[0, 100],
                                gridcolor="#CBD5E1",
                                tickfont=dict(color="#64748B", size=10),
                            ),
                            angularaxis=dict(
                                gridcolor="#CBD5E1",
                                linecolor="#CBD5E1",
                            ),
                        ),
                        showlegend=False,
                        height=400,
                        margin=dict(l=45, r=45, t=30, b=30),
                    )
                    st.plotly_chart(fig, use_container_width=True)

            st.divider()
            st.subheader("🗺️ Дорожная карта развития (Новосибирск)")
            for step in roadmap_data.get("roadmap_steps", []):
                badge_html = get_category_badge(step.get("category", ""))
                st.markdown(
                    f"""
                    <div class="timeline-item">
                        <div class="timeline-dot"></div>
                        <div class="timeline-card">
                            <div style="font-weight:700; margin-bottom:6px;">
                                Шаг {step.get('step_number')}. {step.get('title')}
                            </div>
                            <div style="margin-bottom:8px;">{badge_html} <span class="badge-diff">{step.get('difficulty')}</span></div>
                            <div style="color:#334155;">{step.get('description', '')}</div>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

            st.markdown("<br>", unsafe_allow_html=True)
            with st.expander("✏️ Отредактировать шаги или пересчитать план с помощью ИИ", expanded=False):
                steps_df = pd.DataFrame(
                    roadmap_data.get("roadmap_steps", []),
                    columns=["step_number", "category", "title", "difficulty", "description"],
                )
                edited_df = st.data_editor(
                    steps_df,
                    num_rows="dynamic",
                    use_container_width=True,
                    column_config={
                        "step_number": st.column_config.NumberColumn("Шаг", width="small"),
                        "category": st.column_config.TextColumn("Категория", width="medium"),
                        "title": st.column_config.TextColumn("Программа / Учебное заведение", width="large"),
                        "difficulty": st.column_config.SelectboxColumn(
                            "Сложность", options=["Базовый", "Средний", "Продвинутый", "Целевой ориентир"]
                        ),
                        "description": st.column_config.TextColumn("Действие и ссылка", width="large"),
                    },
                )
                col_save, col_recalc = st.columns([1, 2])
                with col_save:
                    if st.button("💾 Сохранить правки", use_container_width=True):
                        roadmap_data["roadmap_steps"] = edited_df.to_dict(orient="records")
                        save_session(session_id, user_profile, chat_history, roadmap_data)
                        st.success("Изменения сохранены!")
                        st.rerun()
                with col_recalc:
                    recalc_prompt = st.text_input(
                        "Пожелание для пересчета",
                        label_visibility="collapsed",
                        placeholder="Например: «Замени вуз на колледж» или «Добавь больше олимпиад»...",
                    )
                    if st.button("✨ Пересчитать план с ИИ", type="primary", use_container_width=True):
                        allowed, _ = check_and_increment_limit(session_id, MAX_REQUESTS_PER_SESSION)
                        if not allowed:
                            st.error("Лимит запросов исчерпан.")
                        else:
                            roadmap_data["roadmap_steps"] = edited_df.to_dict(orient="records")
                            with st.spinner("ИИ обновляет твой маршрут..."):
                                roadmap_data = agent.recalculate_plan(
                                    roadmap_data,
                                    recalc_prompt or "Обнови план с учетом ручных правок",
                                    catalog_data,
                                )
                            save_session(session_id, user_profile, chat_history, roadmap_data)
                            st.rerun()

    # ВКЛАДКА 3: ЭКСПОРТ И ПЕРСОНАЛЬНАЯ ССЫЛКА
    with tab_export:
        st.subheader("Персональная ссылка для родителей и педагога")
        st.write("Скопируйте параметр ниже и добавьте к адресу сайта — по нему откроется ваша траектория:")
        st.code(f"?session_id={session_id}", language="text")
        st.divider()
        st.subheader("Скачать готовую траекторию")
        if not roadmap_data:
            st.warning("Сначала сформируйте траекторию во вкладке 1, чтобы скачать отчет.")
        else:
            col_pdf, col_docx = st.columns(2)
            with col_pdf:
                pdf_bytes = create_pdf_bytes(roadmap_data, user_profile)
                st.download_button(
                    label="📄 Скачать отчет в PDF",
                    data=pdf_bytes,
                    file_name=f"trajectory_nsk_{session_id}.pdf",
                    mime="application/pdf",
                    use_container_width=True,
                )
            with col_docx:
                docx_bytes = create_docx_bytes(roadmap_data, user_profile)
                st.download_button(
                    label="📝 Скачать отчет в DOCX",
                    data=docx_bytes,
                    file_name=f"trajectory_nsk_{session_id}.docx",
                    mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    use_container_width=True,
                )

    # ВКЛАДКА 4: ВИТРИНА ВЕРИФИЦИРОВАННОГО КАТАЛОГА НОВОСИБИРСКА
    with tab_catalog:
        st.subheader("Верифицированная база программ и учебных заведений Новосибирска")
        st.caption("Именно на эти проверенные данные опирается ИИ-наставник при построении траектории (защита от выдуманных программ).")
        f_col1, f_col2 = st.columns(2)
        directions = ["Все направления"] + sorted(list({item.get("direction", "") for item in catalog_data if item.get("direction")}))
        selected_dir = f_col1.selectbox("Направление", directions)
        only_free = f_col2.checkbox("Только бесплатные кружки, курсы и олимпиады", value=False)

        filtered = [
            item for item in catalog_data
            if (selected_dir == "Все направления" or item.get("direction") == selected_dir)
            and (not only_free or "бесплатно" in item.get("cost", "").lower())
        ]
        st.write(f"Найдено программ: {len(filtered)}")

        grid_cols = st.columns(2)
        for idx, item in enumerate(filtered):
            with grid_cols[idx % 2]:
                badge = get_category_badge(item.get("type", ""))
                link = item.get("url", "#")
                st.markdown(
                    f"""
                    <div class="catalog-card">
                        <div style="margin-bottom:8px;">{badge} <span class="badge-diff">{item.get('grades', '')}</span></div>
                        <div style="font-weight:700; font-size:16px; margin-bottom:6px;">{item.get('title')}</div>
                        <div style="color:#475569; font-size:14px; margin-bottom:4px;">📍 {item.get('city')} · 💳 {item.get('cost')}</div>
                        <a class="catalog-link" href="{link}" target="_blank">Перейти на официальный сайт →</a>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )