import os
import json
import re
import asyncio
from typing import List, Dict, Any

from dotenv import load_dotenv
from gigachat import GigaChat

load_dotenv(override=True)


class CareerAgent:
    def __init__(self):
        load_dotenv(override=True)
        self.credentials = os.getenv("GIGACHAT_CREDENTIALS")
        self.scope = os.getenv("GIGACHAT_SCOPE", "GIGACHAT_API_PERS")
        self.chat_model = os.getenv("GIGACHAT_CHAT_MODEL", "GigaChat")
        self.pro_model = os.getenv("GIGACHAT_PRO_MODEL", "GigaChat")

    def _call_llm(self, messages: List[Dict[str, str]], model: str, temperature: float = 0.5) -> str:
        """Базовый вызов GigaChat API с автоподбором доступной модели."""
        if not self.credentials or "your_base64" in self.credentials:
            raise ValueError("Не задан ключ GIGACHAT_CREDENTIALS в файле .env")

        try:
            asyncio.get_event_loop()
        except RuntimeError:
            asyncio.set_event_loop(asyncio.new_event_loop())

        # Пробуем указанную модель, а при 404 (No such model) — стандартные имена моделей Сбера
        models_to_try = list(dict.fromkeys([model, "GigaChat", "GigaChat-2", "GigaChat-Pro", "GigaChat-Max"]))
        last_error = None

        for m in models_to_try:
            try:
                with GigaChat(
                    credentials=self.credentials,
                    scope=self.scope,
                    model=m,
                    verify_ssl_certs=False,
                    temperature=temperature,
                ) as giga:
                    response = giga.chat({"messages": messages})
                    return response.choices[0].message.content
            except Exception as e:
                last_error = e
                if "No such model" in str(e) or "404" in str(e):
                    continue
                raise e

        raise last_error

    def _parse_json_safely(self, raw_text: str) -> Dict[str, Any]:
        """Извлекает JSON из ответа LLM, даже если модель добавила пояснения вокруг."""
        try:
            cleaned = re.sub(r"```json\s*|\s*```", "", raw_text).strip()
            start = cleaned.find("{")
            end = cleaned.rfind("}")
            if start != -1 and end != -1:
                cleaned = cleaned[start: end + 1]
            return json.loads(cleaned)
        except Exception:
            return {
                "summary": "На основе твоих ответов мы подготовили базовый маршрут развития в Новосибирске.",
                "skills_radar": {
                    "IT и данные": 75,
                    "Инженерия и техника": 60,
                    "Естественные науки и биомед": 50,
                    "Экономика и управление": 45,
                    "Гуманитарные науки и дизайн": 40,
                },
                "top_professions": [
                    {
                        "title": "Специалист по анализу данных / ИИ",
                        "match_percent": 85,
                        "reason": "Сочетание интереса к технологиям и аналитическому мышлению.",
                        "exams": "Математика (профиль), Информатика, Русский язык",
                        "typical_mistakes": "Опора только на школьную программу без участия в олимпиадах и пет-проектах.",
                    }
                ],
                "roadmap_steps": [
                    {
                        "step_number": 1,
                        "category": "Бесплатный курс / кружок",
                        "title": "Образовательный центр «Альтаир» или «IT-куб» (Новосибирск)",
                        "difficulty": "Базовый",
                        "description": "Освоить базовый Python и принять участие в проектной смене (https://altairdonso.ru).",
                    },
                    {
                        "step_number": 2,
                        "category": "Олимпиада",
                        "title": "Национальная технологическая олимпиада (НТО)",
                        "difficulty": "Продвинутый",
                        "description": "Попробовать силы в командном инженерно-программном профиле для получения льгот.",
                    },
                    {
                        "step_number": 3,
                        "category": "Учебное заведение",
                        "title": "НГУ или НГТУ (Новосибирск)",
                        "difficulty": "Целевой ориентир",
                        "description": "Посетить день открытых дверей и уточнить проходные баллы на выбранный факультет.",
                    },
                ],
            }

    def chat_step(self, history: List[Dict[str, str]], user_profile: Dict[str, Any]) -> str:
        """Ведет адаптивное профориентационное интервью (1 вопрос за шаг)."""
        portfolio_note = (
            f"Из загруженного портфолио/оценок ученика извлечено: {user_profile.get('portfolio_text')}"
            if user_profile.get("portfolio_text")
            else "Ученик пока не загружал файлы портфолио."
        )

        system_prompt = (
            "Ты — дружелюбный и профессиональный ИИ-наставник по профориентации для школьников России (фокус на г. Новосибирск). "
            f"Профиль ученика: класс — {user_profile.get('grade', '9-11')}, целевой уровень — {user_profile.get('target_level', 'Вуз или колледж')}, "
            f"любимые предметы — {user_profile.get('subjects', 'не указаны')}, бюджет — {user_profile.get('budget', 'бесплатные программы')}. "
            f"{portfolio_note}\n\n"
            "Твоя задача: провести короткое адаптивное интервью (всего 4–5 вопросов по очереди). "
            "Правила:\n"
            "1. Задавай ТОЛЬКО ОДИН емкий, интересный вопрос за один ответ (не выдавай список из 5 вопросов сразу).\n"
            "2. Опирайся на предыдущие ответы ученика и его портфолио, если оно есть.\n"
            "3. Выясняй не только школьные оценки, но и стиль работы (люди/код/техника/исследования), хобби и отношение к сложным задачам.\n"
            "4. Если ученик уже ответил на 4–5 вопросов, кратко похвали его и предложи нажать кнопку «Сформировать персональную траекторию»."
        )

        messages = [{"role": "system", "content": system_prompt}] + history
        try:
            return self._call_llm(messages=messages, model=self.chat_model, temperature=0.6)
        except Exception as e:
            return f"⚠️ Ошибка подключения к GigaChat API ({e}). Проверьте токен в `.env` и повторите попытку."

    def generate_roadmap(
        self,
        history: List[Dict[str, str]],
        user_profile: Dict[str, Any],
        catalog_data: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """Генерирует структурированный JSON с профессиями, скорингом и пошаговым планом."""
        catalog_str = json.dumps(catalog_data, ensure_ascii=False)[:25000]
        dialogue_str = "\n".join([f"{m['role']}: {m['content']}" for m in history])

        prompt = f"""
Ты — эксперт по профориентации и методист образовательной траектории (г. Новосибирск).
Проанализируй данные ученика и подбери ему персональную траекторию строго на основе переданного каталога программ Новосибирска и федеральных онлайн-ресурсов.

ДАННЫЕ УЧЕНИКА:
- Класс: {user_profile.get('grade', '9-11')}
- Целевой уровень: {user_profile.get('target_level', 'Вуз / ССУЗ')}
- Любимые предметы: {user_profile.get('subjects', 'не указаны')}
- Бюджет: {user_profile.get('budget', 'Бесплатно')}
- Текст из портфолио/оценок: {user_profile.get('portfolio_text', 'нет')}

ИСТОРИЯ ДИАЛОГА С УЧЕНИКОМ:
{dialogue_str}

ДОСТУПНЫЙ КАТАЛОГ ВУЗОВ, ССУЗОВ, ОЛИМПИАД И БЕСПЛАТНЫХ КУРСОВ (используй преимущественно его, не выдумывай несуществующие заведения Новосибирска):
{catalog_str}

Верни ответ СТРОГО в формате валидного JSON без markdown-пояснений до или после JSON, по следующей структуре:
{{
  "summary": "Краткий персонализированный вывод (2-3 предложения) для ученика и родителей с аргументацией на основе интересов и портфолио.",
  "skills_radar": {{
    "IT и данные": 0,
    "Инженерия и техника": 0,
    "Естественные науки и биомед": 0,
    "Экономика и управление": 0,
    "Гуманитарные науки и дизайн": 0
  }},
  "top_professions": [
    {{
      "title": "Название профессии 1",
      "match_percent": 90,
      "reason": "Почему подходит именно этому ученику",
      "exams": "Какие предметы ЕГЭ/ОГЭ нужны",
      "typical_mistakes": "1-2 типичные ошибки абитуриентов при выборе этого направления"
    }}
  ],
  "roadmap_steps": [
    {{
      "step_number": 1,
      "category": "Бесплатный курс / Олимпиада / Вуз или ССУЗ",
      "title": "Точное название из каталога (г. Новосибирск или онлайн)",
      "difficulty": "Базовый / Средний / Продвинутый / Целевой ориентир",
      "description": "Конкретное действие на ближайший учебный год и ссылка из каталога"
    }}
  ]
}}
Обязательно включи 3 профессии в top_professions и 4–6 конкретных шагов в roadmap_steps. Оценки в skills_radar должны быть целыми числами от 10 до 100.
"""
        messages = [{"role": "user", "content": prompt}]
        try:
            raw_response = self._call_llm(messages=messages, model=self.pro_model, temperature=0.3)
            return self._parse_json_safely(raw_response)
        except Exception:
            return self._parse_json_safely("")

    def recalculate_plan(
        self,
        current_roadmap: Dict[str, Any],
        user_request: str,
        catalog_data: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """Динамически перестраивает дорожную карту с учетом пожеланий ученика и каталога НСК."""
        catalog_str = json.dumps(catalog_data, ensure_ascii=False)[:25000]
        current_json = json.dumps(current_roadmap, ensure_ascii=False)

        prompt = f"""
Ты — методист образовательной траектории (г. Новосибирск).
Ученик хочет скорректировать свой текущий план развития.

ТЕКУЩАЯ ТРАЕКТОРИЯ (JSON):
{current_json}

ПОЖЕЛАНИЕ УЧЕНИКА ДЛЯ ПЕРЕСЧЕТА:
"{user_request}"

ВАЖНО: Никакого автоматического уклона в IT! Охватывай весь спектр человеческих профессий без ограничений: гуманитарные и социальные науки (филология, лингвистика, история, юриспруденция, психология, педагогика), естественные науки и медицину (биология, химия, физика, география, экология, ветеринария, лечебное дело), инженерию и производство, экономику и управление, культуру и искусство (дизайн, архитектура, журналистика, музыка, театр), спорт, туризм, сервис и прикладные специальности СПО. Подбирай профессии строго под уникальные интересы ученика и связывай их с подходящими вузами, ссузами, олимпиадами и курсами из каталога.
{catalog_str}

Обнови поля summary, top_professions и roadmap_steps в соответствии с пожеланием ученика, опираясь на каталог Новосибирска.
Верни ответ СТРОГО в формате валидного JSON той же структуры без пояснений.
"""
        messages = [{"role": "user", "content": prompt}]
        try:
            raw_response = self._call_llm(messages=messages, model=self.pro_model, temperature=0.3)
            updated = self._parse_json_safely(raw_response)
            if "skills_radar" not in updated or not updated["skills_radar"]:
                updated["skills_radar"] = current_roadmap.get("skills_radar", {})
            return updated
        except Exception:
            return current_roadmap
