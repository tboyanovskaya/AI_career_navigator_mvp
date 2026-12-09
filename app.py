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

# Кастомный современный EdTech-дизайн (CSS)
st.markdown(
    """
    <style>
    @import url('https://googleapis.com');

    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }

    /* Убираем лишние верхние отступы */
    .block-container {
        padding-top: 1.5rem;
        padding-bottom: 2rem;
    }

    /* Стилизация шапки-баннера */
    .hero-banner {
        background: linear-gradient(135deg, #0F766E 0%, #0D9488 50%, #10B981 100%);
        padding: 1.75rem 2rem;
        border-radius: 16px;
        color: white;
        margin-bottom: 1.5rem;
        box-shadow: 0 10px 25px -5px rgba(15, 118, 110, 0.25);
    }
    .hero-badge {
        display: inline-block;
        background: rgba(255, 255, 255, 0.2);
        backdrop-filter: blur(4px);
        padding: 0.25rem 0.75rem;
        border-radius: 999px;
        font-size: 0.8rem;
        font-weight: 600;
        margin-bottom: 0.6rem;
    }
    .hero-title {
        font-size: 1.85rem;
        font-weight: 700;
        margin: 0;
        line-height: 1.2;
    }
    .hero-subtitle {
        font-size: 0.98rem;
        opacity: 0.92;
        margin-top: 0.5rem;
        margin-bottom: 0;
    }

    /* Карточки профессий */
    .prof-card {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 14px;
        padding: 1.25rem;
        margin-bottom: 1rem;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.04);
        transition: transform 0.15s ease, box-shadow 0.15s ease;
    }
    .prof-card:hover {
        box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.08);
    }
    .prof-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 0.6rem;
    }
    .prof-title {
        font-size: 1.1rem;
        font-weight: 700;
        color: #0F172A;
    }
    .match-badge {
        background: #ECFDF5;
        color: #047857;
        border: 1px solid #A7F3D0;
        padding: 0.2rem 0.65rem;
        border-radius: 999px;
        font-size: 0.8rem;
        font-weight: 600;
    }
    .exam-pill {
        display: inline-block;
        background: #F1F5F9;
        color: #334155;
        padding: 0.25rem 0.6rem;
        border-radius: 6px;
        font-size: 0.82rem;
        font-weight: 500;
        margin-top: 0.5rem;
    }
    .mistake-box {
        background: #FFFBEB;
        border-left: 3px solid #F59E0B;
        padding: 0.6rem 0.85rem;
        border-radius: 0 8px 8px 0;
        font-size: 0.85rem;
        color: #92400E;
        margin-top: 0.75rem;
    }

    /* Карточки шагов для режима родителя */
    .step-card {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-left: 4px solid #0F766E;
        border-radius: 12px;
        padding: 1rem 1.25rem;
        margin-bottom: 0.8rem;
        box-shadow: 0 2px 4px rgba(0,0,0,0.03);
    }

    /* Стилизация кнопок */
    .stButton > button[kind="primary"] {
        background: linear-gradient(135deg, #0F766E 0%, #0D9488 100%);
        border: none;
        border-radius: 10px;
        padding: 0.6rem 1.2rem;
        font-weight: 600;
        box-shadow: 0 4px 12px rgba(15, 118, 110, 0.25);
    }
    .stButton > button {
        border-radius: 10px;
        font-weight: 500;
    }

    /* Стилизация вкладок */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        background-color: #E2E8F0;
        padding: 5px;
        border-radius: 12px;
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 8px;
        padding: 8px 16px;
        font-weight: 600;
    }
    .stTabs [aria-selected="true"] {
        background-color: #FFFFFF !important;
        box-shadow: 0 2px 6px rgba(0,0,0,0.06);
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


catalog_data = load_catalog()
agent = CareerAgent()

# 1. Инициализация изолированной сессии по URL (?session_id=...)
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

# 2. Боковая панель
with st.sidebar:
    st.markdown("### 🧭 Траектория.ИИ")
    st.caption("Персональный навигатор по образованию и профессиям")

    view_mode = st.radio(
        "Режим отображения:",
        ["🎒 Кабинет ученика", "👨‍👩‍👧 Режим родителя / педагога"],
        help="Переключатель между конструктором для школьника и аналитикой для семьи.",
    )

    st.divider()
    st.markdown("#### 👤 Профиль ученика")
    grade = st.selectbox(
        "Класс обучения",
        ["8 класс", "9 класс", "10 класс", "11 класс"],
        index=["8 класс", "9 класс", "10 класс", "11 класс"].index(user_profile.get("grade", "9 класс")),
    )
    target_level = st.selectbox(
        "Целевой уровень",
        ["Вуз", "ССУЗ (Колледж)", "Пока не определился"],
        index=["Вуз", "ССУЗ (Колледж)", "Пока не определился"].index(
            user_profile.get("target_level", "Вуз")
            if user_profile.get("target_level") in ["Вуз", "ССУЗ (Колледж)", "Пока не определился"]
            else "Вуз"
        ),
    )
    subjects = st.text_input("Любимые предметы", value=user_profile.get("subjects", "Математика, Информатика"))
    budget = st.selectbox(
        "Формат и бюджет",
        ["Только бесплатные курсы и бюджет", "Бесплатные + платные программы"],
        index=0,
    )

    st.markdown("#### 📂 Портфолио и оценки")
    uploaded_file = st.file_uploader(
        "Грамоты, дипломы или выписка (PDF, DOCX, TXT)",
        type=["pdf", "docx", "txt"],
    )
    if uploaded_file is not None:
        parsed_text = extract_text_from_file(uploaded_file)
        user_profile["portfolio_text"] = parsed_text
        st.success(f"Распознан: {uploaded_file.name} ({len(parsed_text)} симв.)")

    user_profile.update({
        "grade": grade,
        "target_level": target_level,
        "subjects": subjects,
        "budget": budget,
    })
    save_session(session_id, user_profile, chat_history, roadmap_data)

    st.divider()
    st.markdown(f"**🔒 ID сессии:** `{session_id}`")
    st.progress(min(req_count / MAX_REQUESTS_PER_SESSION, 1.0))
    st.caption(f"Лимит запросов к ИИ: **{req_count} / {MAX_REQUESTS_PER_SESSION}**")

    global_stats = get_global_stats()
    st.caption(f"📊 Всего сессий в сервисе: **{global_stats['total_sessions']}**")

# 3. Верхний красивый баннер
st.markdown(
    """
    <div class="hero-banner">
        <div class="hero-badge">📍 Пилотный регион: г. Новосибирск • На базе GigaChat</div>
        <h1 class="hero-title">Траектория.ИИ — Навигатор профессий</h1>
        <p class="hero-subtitle">Интеллектуальный подбор профессии, бесплатных курсов подготовки, олимпиад, колледжей и вузов под твои интересы и портфолио</p>
    </div>
    """,
    unsafe_allow_html=True,
)

# 4. Основная область
if view_mode == "👨‍👩‍👧 Режим родителя / педагога":
    st.info(
        "👨‍👩‍👧 **Режим для родителей и педагогов:** здесь собрана прозрачная аргументация выбора ИИ, "
        "требования ЕГЭ/ОГЭ, бюджетные места и проверенные бесплатные программы подготовки в Новосибирске."
    )
    if not roadmap_data:
        st.warning("Траектория еще не сформирована. Переключитесь в «Кабинет ученика» и пройдите короткое интервью с ИИ.")
    else:
        st.markdown("### 💡 Аргументация выбора ИИ-наставника")
        st.success(roadmap_data.get("summary", ""))

        st.markdown("### 🎓 Рекомендуемый маршрут (вузы, ссузы и бесплатные курсы Новосибирска)")
        for step in roadmap_data.get("roadmap_steps", []):
            st.markdown(
                f"""
                <div class="step-card">
                    <div style="font-size:0.8rem; color:#0F766E; font-weight:600;">ШАГ {step.get('step_number')} • {step.get('category')} • Сложность: {step.get('difficulty')}</div>
                    <div style="font-size:1.05rem; font-weight:700; color:#0F172A; margin:4px 0;">{step.get('title')}</div>
                    <div style="font-size:0.92rem; color:#334155;">{step.get('description')}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
else:
    tab_chat, tab_plan, tab_export = st.tabs([
        "💬 1. Интервью с ИИ-наставником",
        "🗺️ 2. Карта профессий и редактор",
        "📤 3. Экспорт и ссылка для семьи",
    ])

    # ВКЛАДКА 1: ДИАЛОГ С ИИ
    with tab_chat:
        if not chat_history:
            welcome_msg = (
                f"Привет! Я твой ИИ-наставник по профориентации в Новосибирске. "
                f"Вижу, что ты учишься в **{grade}** и интересуешься предметами: **{subjects}**. "
                f"Расскажи, чем тебе нравится заниматься в свободное время и какие задачи приносят больше удовольствия?"
            )
            chat_history.append({"role": "assistant", "content": welcome_msg})
            save_session(session_id, user_profile, chat_history, roadmap_data)

        for msg in chat_history:
            avatar = "🧭" if msg["role"] == "assistant" else "🎒"
            with st.chat_message(msg["role"], avatar=avatar):
                st.write(msg["content"])

        user_msg = st.chat_input("Напиши ответ ИИ-наставнику...")
        if user_msg:
            allowed, new_count = check_and_increment_limit(session_id, MAX_REQUESTS_PER_SESSION)
            if not allowed:
                st.error("Достигнут лимит запросов к ИИ в рамках одной сессии. Нажмите «Сформировать траекторию».")
            else:
                chat_history.append({"role": "user", "content": user_msg})
                with st.chat_message("user", avatar="🎒"):
                    st.write(user_msg)
                with st.chat_message("assistant", avatar="🧭"):
                    with st.spinner("GigaChat анализирует ответ..."):
                        reply = agent.chat_step(chat_history, user_profile)
                        st.write(reply)
                chat_history.append({"role": "assistant", "content": reply})
                save_session(session_id, user_profile, chat_history, roadmap_data)
                st.rerun()

        st.divider()
        col_btn1, col_btn2 = st.columns([2.5, 1])
        with col_btn1:
            if st.button("🚀 Сформировать персональную траекторию", type="primary", use_container_width=True):
                allowed, _ = check_and_increment_limit(session_id, MAX_REQUESTS_PER_SESSION)
                if not allowed:
                    st.error("Лимит запросов исчерпан.")
                else:
                    with st.spinner("GigaChat-3-Pro подбирает профессии, вузы/ссузы и бесплатные курсы Новосибирска..."):
                        roadmap_data = agent.generate_roadmap(chat_history, user_profile, catalog_data)
                        save_session(session_id, user_profile, chat_history, roadmap_data)
                        st.success("Готово! Откройте вкладку «2. Карта профессий и редактор».")
        with col_btn2:
            if st.button("🔄 Новая сессия", use_container_width=True):
                new_sid = create_session()
                st.query_params["session_id"] = new_sid
                st.rerun()

    # ВКЛАДКА 2: ТРАЕКТОРИЯ И ИНТЕРАКТИВНЫЙ РЕДАКТОР
    with tab_plan:
        if not roadmap_data:
            st.info("👈 Ответьте на 3–5 вопросов во вкладке «Интервью с ИИ-наставником» и нажмите «Сформировать персональную траекторию».")
        else:
            col_sum, col_chart = st.columns([1.3, 1])
            with col_sum:
                st.markdown("### 🎯 Резюме и Топ-3 профессии")
                st.info(roadmap_data.get("summary", ""))
                for prof in roadmap_data.get("top_professions", []):
                    st.markdown(
                        f"""
                        <div class="prof-card">
                            <div class="prof-header">
                                <div class="prof-title">{prof.get('title')}</div>
                                <div class="match-badge">Совпадение {prof.get('match_percent')}%</div>
                            </div>
                            <div style="font-size:0.92rem; color:#334155;">{prof.get('reason')}</div>
                            <div class="exam-pill">📚 Экзамены: {prof.get('exams')}</div>
                            <div class="mistake-box">⚠️ Типичные ошибки абитуриентов: {prof.get('typical_mistakes')}</div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
            with col_chart:
                st.markdown("### 📊 Профиль склонностей")
                skills = roadmap_data.get("skills_radar", {})
                if skills:
                    categories = list(skills.keys())
                    values = list(skills.values())
                    fig = go.Figure(
                        data=go.Scatterpolar(
                            r=values + [values[0]],
                            theta=categories + [categories[0]],
                            fill="toself",
                            fillcolor="rgba(15, 118, 110, 0.2)",
                            line=dict(color="#0F766E", width=2.5),
                            name="Склонности",
                        )
                    )
                    fig.update_layout(
                        polar=dict(
                            radialaxis=dict(visible=True, range=[0, 100], gridcolor="#E2E8F0"),
                            angularaxis=dict(gridcolor="#E2E8F0"),
                        ),
                        paper_bgcolor="rgba(0,0,0,0)",
                        plot_bgcolor="rgba(0,0,0,0)",
                        showlegend=False,
                        height=420,
                        margin=dict(l=45, r=45, t=30, b=30),
                    )
                    st.plotly_chart(fig, use_container_width=True)

            st.divider()
            st.markdown("### 🛠️ Интерактивный конструктор образовательной траектории")
            st.caption("Редактируйте шаги, меняйте сложность, добавляйте свои задачи или попросите ИИ перестроить план:")
            steps_df = pd.DataFrame(roadmap_data.get("roadmap_steps", []))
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
            col_save, col_recalc = st.columns([1, 2.2])
            with col_save:
                if st.button("💾 Сохранить правки", use_container_width=True):
                    roadmap_data["roadmap_steps"] = edited_df.to_dict(orient="records")
                    save_session(session_id, user_profile, chat_history, roadmap_data)
                    st.success("План сохранен!")
            with col_recalc:
                c_inp, c_btn = st.columns([2, 1])
                with c_inp:
                    recalc_prompt = st.text_input(
                        "Пожелание для ИИ",
                        label_visibility="collapsed",
                        placeholder="Например: замени вуз на колледж или добавь олимпиады...",
                    )
                with c_btn:
                    if st.button("✨ Пересчитать с ИИ", type="primary", use_container_width=True):
                        allowed, _ = check_and_increment_limit(session_id, MAX_REQUESTS_PER_SESSION)
                        if not allowed:
                            st.error("Лимит запросов исчерпан.")
                        else:
                            roadmap_data["roadmap_steps"] = edited_df.to_dict(orient="records")
                            with st.spinner("ИИ перестраивает маршрут..."):
                                roadmap_data = agent.recalculate_plan(
                                    roadmap_data,
                                    recalc_prompt or "Обнови план с учетом ручных правок в таблице",
                                    catalog_data,
                                )
                                save_session(session_id, user_profile, chat_history, roadmap_data)
                                st.rerun()

    # ВКЛАДКА 3: ЭКСПОРТ И ПЕРСОНАЛЬНАЯ ССЫЛКА
    with tab_export:
        st.markdown("### 🔗 Персональная ссылка для родителей и педагога")
        st.write("Отправьте ссылку с этим параметром сессии — при открытии сразу загрузятся ваши результаты:")
        st.code(f"?session_id={session_id}", language="text")

        st.divider()
        st.markdown("### 📥 Скачать готовую образовательную траекторию")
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
                    type="primary",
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
