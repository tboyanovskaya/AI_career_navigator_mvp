# 🧭 Навигатор профессий (Траектория.ИИ)
**Пилот: г. Новосибирск | Хакатон «ИИ для образования»**

Интеллектуальный профориентационный ИИ-агент и конструктор образовательной траектории для школьников 8–11 классов. Помогает пройти адаптивное интервью, проанализировать портфолио/оценки и построить пошаговый план подготовки с опорой на верифицированную базу вузов, ссузов и бесплатных кружков Новосибирска.

## 🛠 Стек технологий
* **Frontend:** Streamlit, Plotly
* **LLM:** GigaChat API
* **Backend & DB:** Python 3.11, SQLite3 (WAL mode, изоляция по `session_id`, Rate Limiting)
* **Export & Parsing:** pypdf, python-docx, fpdf2
* **Deploy:** Docker, Docker Compose

## 🚀 Быстрый старт (через Docker)

1. **Клонируйте репозиторий:**
   ```bash
   git clone https://github.com
   cd AI_career_navigator_mvp
   ```

2. **Настройте переменные окружения:**
   Скопируйте шаблон `.env.example` в `.env` и впишите ключ авторизации GigaChat:
   ```bash
   cp .env.example .env
   ```

3. **Запустите сервис:**
   ```bash
   docker compose up -d --build
   ```
   Приложение будет доступно по адресу: `http://localhost:8501`

## 💻 Локальный запуск (без Docker)

```bash
python -m venv venv
source venv/bin/activate  # для Windows: venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

## 🔒 Безопасность и архитектура данных
* Каждому пользователю присваивается уникальный `session_id`, который передается в URL (`?session_id=...`) для сохранения и шеринга траектории.
* На уровне БД установлен лимит запросов к LLM (`MAX_REQUESTS_PER_SESSION=20`) для защиты от перерасхода токенов.
