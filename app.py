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

st.set_page_config(page_title="Навигатор профессий — Новосибирск", page_icon="🧭", layout="wide")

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

# 2. Боковая панель: Роль кабинета, профиль ученика, загрузка портфолио, лимиты
with st.sidebar:
    st.title("🧭 Траектория.ИИ")
    st.caption("Пилотный регион: **г. Новосибирск**")

    view_mode = st.radio(
        "Режим кабинета:",
        ["🎒 Кабинет ученика", "👨‍👩‍👧 Режим родителя / педагога"],
        help="Переключатель отображения: редактирование для школьника или аналитика и бюджет для родителей.",
    )

    st.divider()
    st.subheader("1. Профиль и параметры")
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
    budget_options = ["Только бесплатные курсы и бюджет", "Бесплатные + платные программы"]
    saved_budget = user_profile.get("budget", budget_options[0])
    budget = st.selectbox(
        "Формат и бюджет",
        budget_options,
        index=budget_options.index(saved_budget) if saved_budget in budget_options else 0,
    )


    st.subheader("2. Портфолио и оценки")
    uploaded_file = st.file_uploader(
        "Загрузите грамоты или выписку оценок (PDF, DOCX, TXT)",
        type=["pdf", "docx", "txt"],
    )
    if uploaded_file is not None:
        parsed_text = extract_text_from_file(uploaded_file)
        user_profile["portfolio_text"] = parsed_text
        st.success(f"Файл «{uploaded_file.name}» успешно распознан ({len(parsed_text)} симв.)")

    # Сохраняем изменения профиля
    user_profile.update({
        "grade": grade,
        "target_level": target_level,
        "subjects": subjects,
        "budget": budget,
    })
    save_session(session_id, user_profile, chat_history, roadmap_data)

    st.divider()
    st.caption(f"🔒 ID сессии: `{session_id}`")
    st.progress(min(req_count / MAX_REQUESTS_PER_SESSION, 1.0))
    st.caption(f"Запросов к ИИ: **{req_count} / {MAX_REQUESTS_PER_SESSION}**")

    global_stats = get_global_stats()
    st.caption(f"📊 Всего сессий в системе: {global_stats['total_sessions']}")

# 3. Основная область
st.header("ИИ-навигатор профессий и образовательной траектории")

if view_mode == "👨‍👩‍👧 Режим родителя / педагога":
    st.info(
        "Вы находитесь в **режиме просмотра для родителей и педагогов**. Здесь собрана аргументация выбора, "
        "требования ЕГЭ/ОГЭ, бюджетные места и бесплатные курсы подготовки в Новосибирске."
    )
    if not roadmap_data:
        st.warning("Траектория еще не сформирована. Переключитесь в «Кабинет ученика» и пройдите интервью с ИИ.")
    else:
        st.subheader("Аргументация выбора ИИ")
        st.write(roadmap_data.get("summary", ""))
        st.subheader("Рекомендуемые учебные заведения и бесплатные программы (Новосибирск)")
        for step in roadmap_data.get("roadmap_steps", []):
            with st.expander(f"Шаг {step.get('step_number')}: {step.get('title')} ({step.get('category')})", expanded=True):
                st.write(f"**Сложность:** {step.get('difficulty')}")
                st.write(step.get("description"))
else:
    tab_chat, tab_plan, tab_export = st.tabs([
        "💬 1. Интервью с ИИ-наставником",
        "🗺️ 2. Траектория и редактор",
        "📤 3. Экспорт и персональная ссылка",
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
            with st.chat_message(msg["role"]):
                st.write(msg["content"])

        user_msg = st.chat_input("Напиши ответ ИИ-наставнику...")
        if user_msg:
            allowed, new_count = check_and_increment_limit(session_id, MAX_REQUESTS_PER_SESSION)
            if not allowed:
                st.error("Достигнут лимит запросов к ИИ в рамках одной сессии. Перейдите к формированию траектории.")
            else:
                chat_history.append({"role": "user", "content": user_msg})
                with st.chat_message("user"):
                    st.write(user_msg)
                with st.chat_message("assistant"):
                    with st.spinner("GigaChat анализирует ответ..."):
                        reply = agent.chat_step(chat_history, user_profile)
                        st.write(reply)
                chat_history.append({"role": "assistant", "content": reply})
                save_session(session_id, user_profile, chat_history, roadmap_data)
                st.rerun()

        st.divider()
        col_btn1, col_btn2 = st.columns([2, 1])
        with col_btn1:
            if st.button("🚀 Сформировать персональную траекторию", type="primary", use_container_width=True):
                allowed, _ = check_and_increment_limit(session_id, MAX_REQUESTS_PER_SESSION)
                if not allowed:
                    st.error("Лимит запросов исчерпан.")
                else:
                    with st.spinner("GigaChat-3-Pro подбирает профессии, вузы/ссузы и бесплатные курсы Новосибирска..."):
                        roadmap_data = agent.generate_roadmap(chat_history, user_profile, catalog_data)
                        save_session(session_id, user_profile, chat_history, roadmap_data)
                    st.success("Траектория готова! Перейдите на вкладку «2. Траектория и редактор».")
        with col_btn2:
            if st.button("🔄 Начать новую сессию", use_container_width=True):
                new_sid = create_session()
                st.query_params["session_id"] = new_sid
                st.rerun()

    # ВКЛАДКА 2: ТРАЕКТОРИЯ И ИНТЕРАКТИВНЫЙ РЕДАКТОР
    with tab_plan:
        if not roadmap_data:
            st.info("Сначала ответьте на 3–5 вопросов во вкладке «Интервью с ИИ-наставником» и нажмите «Сформировать траекторию».")
        else:
            st.subheader("Резюме и профиль склонностей")
            col_sum, col_chart = st.columns([1.2, 1])

            with col_sum:
                st.write(roadmap_data.get("summary", ""))
                st.markdown("#### Топ-3 подходящих профессии")
                for prof in roadmap_data.get("top_professions", []):
                    with st.expander(f"🎯 {prof.get('title')} — совпадение {prof.get('match_percent')}%", expanded=True):
                        st.write(f"**Почему подходит:** {prof.get('reason')}")
                        st.write(f"**Что сдавать:** {prof.get('exams')}")
                        st.warning(f"**Типичные ошибки:** {prof.get('typical_mistakes')}")

            with col_chart:
                skills = roadmap_data.get("skills_radar", {})
                if skills:
                    categories = list(skills.keys())
                    values = list(skills.values())
                    fig = go.Figure(
                        data=go.Scatterpolar(
                            r=values + [values[0]],
                            theta=categories + [categories[0]],
                            fill="toself",
                            name="Профиль склонностей",
                        )
                    )
                    fig.update_layout(
                        polar=dict(radialaxis=dict(visible=True, range=[0, 100])),
                        showlegend=False,
                        height=380,
                        margin=dict(l=40, r=40, t=30, b=30),
                    )
                    st.plotly_chart(fig, use_container_width=True)

            st.divider()
            st.subheader("🛠️ Интерактивный конструктор плана развития")
            st.caption("Вы можете редактировать названия, сложность, добавлять или удалять шаги прямо в таблице ниже:")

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
                if st.button("💾 Сохранить ручные правки", use_container_width=True):
                    roadmap_data["roadmap_steps"] = edited_df.to_dict(orient="records")
                    save_session(session_id, user_profile, chat_history, roadmap_data)
                    st.success("Изменения сохранены в базу данных!")
            with col_recalc:
                recalc_prompt = st.text_input(
                    "Пожелание для ИИ-пересчета (например: «Замени вуз на колледж» или «Сделай упор на олимпиады»)",
                    label_visibility="collapsed",
                    placeholder="Введите пожелание для пересчета плана с ИИ...",
                )
                if st.button("✨ Пересчитать план с помощью ИИ", use_container_width=True):
                    allowed, _ = check_and_increment_limit(session_id, MAX_REQUESTS_PER_SESSION)
                    if not allowed:
                        st.error("Лимит запросов исчерпан.")
                    else:
                        roadmap_data["roadmap_steps"] = edited_df.to_dict(orient="records")
                        with st.spinner("ИИ перестраивает траекторию под новые параметры..."):
                            roadmap_data = agent.recalculate_plan(
                                roadmap_data,
                                recalc_prompt or "Обнови план с учетом ручных правок в таблице",
                                catalog_data,
                            )
                            save_session(session_id, user_profile, chat_history, roadmap_data)
                        st.rerun()

    # ВКЛАДКА 3: ЭКСПОРТ И ПЕРСОНАЛЬНАЯ ССЫЛКА
    with tab_export:
        st.subheader("Персональная ссылка для родителей и педагога")
        st.write("Скопируйте URL из адресной строки браузера с параметром ниже — по нему откроется именно ваша траектория:")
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