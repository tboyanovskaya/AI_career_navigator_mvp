import os
import json
import re
import asyncio
from typing import List, Dict, Any
from dotenv import load_dotenv
from gigachat import GigaChat

load_dotenv()


class CareerAgent:
    def __init__(self):
        self.credentials = os.getenv("GIGACHAT_CREDENTIALS")
        self.scope = os.getenv("GIGACHAT_SCOPE", "GIGACHAT_API_PERS")
        # Быстрая модель для чата, мощная — для сложной генерации JSON и анализа
        self.chat_model = "GigaChat-3-Lightning"
        self.pro_model = "GigaChat-3-Pro"

    def _call_llm(self, messages: List[Dict[str, str]], model: str, temperature: float = 0.5) -> str:
        """Базовый вызов GigaChat API с созданием event loop для потоков Streamlit."""
        try:
            asyncio.get_event_loop()
        except RuntimeError:
            asyncio.set_event_loop(asyncio.new_event_loop())

        with GigaChat(
            credentials=self.credentials,
            scope=self.scope,
            model=model,
            verify_ssl_certs=False,
            temperature=temperature,
        ) as giga:
            response = giga.chat({"messages": messages})
            return response.choices[0].message.content

    def _parse_json_safely(self, raw_text: str) -> Dict[str, Any]:
        """Извлекает JSON из ответа LLM, даже если модель обернула его в ```json ... ```."""
        try:
            cleaned = re.sub(r"```json\s*|\s*```", "", raw_text).strip()
            return json.loads(cleaned)
        except Exception:
            # Резервный шаблон, чтобы приложение не упало при сбое форматирования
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
                        "description": "Освоить базовый Python и принять участие в проектной смене.",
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
        """
        Ведет адаптивное профориентационное интервью (1 вопрос за шаг).
        """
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
            "4. Если ученик уже ответил на 4–5 вопросов, кратко похвали его и предложи нажать кнопку «Сформировать траекторию»."
        )

        messages = [{"role": "system", "content": system_prompt}] + history
        return self._call_llm(messages=messages, model=self.chat_model, temperature=0.6)

    def generate_roadmap(
        self,
        history: List[Dict[str, str]],
        user_profile: Dict[str, Any],
        catalog_data: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """
        Анализирует диалог, портфолио и кураторский каталог Новосибирска,
        возвращая структурированный JSON с профессиями, скорингом и пошаговым планом.
        """
        catalog_str = json.dumps(catalog_data, ensure_ascii=False)[:6000]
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
      "difficulty": "Базовый / Средний / Продвинутый",
      "description": "Конкретное действие на ближайший учебный год и ссылка, если есть"
    }}
  ]
}}
Обязательно включи 3 профессии в top_professions и 4–6 конкретных шагов в roadmap_steps. Оценки в skills_radar должны быть целыми числами от 10 до 100.
"""
        messages = [{"role": "user", "content": prompt}]
        raw_response = self._call_llm(messages=messages, model=self.pro_model, temperature=0.3)
        return self._parse_json_safely(raw_response)

    def recalculate_plan(
        self,
        current_plan: Dict[str, Any],
        user_edits: str,
        catalog_data: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """
        Пересчитывает и адаптирует существующую траекторию после правок пользователя
        (например: смена вуза на колледж, изменение сложности или пожелания ученика).
        """
        catalog_str = json.dumps(catalog_data, ensure_ascii=False)[:5000]
        plan_str = json.dumps(current_plan, ensure_ascii=False)

        prompt = f"""
Ты — ИИ-методист образовательной траектории (г. Новосибирск).
Ученик отредактировал свой план или изменил параметры обучения. Перестрой `roadmap_steps` и при необходимости скорректируй `summary`, сохранив строго ту же JSON-структуру.

ТЕКУЩИЙ ПЛАН (JSON):
{plan_str}

ИЗМЕНЕНИЯ И ПОЖЕЛАНИЯ УЧЕНИКА:
{user_edits}

КАТАЛОГ ПРОГРАММ НОВОСИБИРСКА И ОНЛАЙН-КУРСОВ:
{catalog_str}

Верни ТОЛЬКО обновленный валидный JSON без лишнего текста.
"""
        messages = [{"role": "user", "content": prompt}]
        raw_response = self._call_llm(messages=messages, model=self.pro_model, temperature=0.3)
        return self._parse_json_safely(raw_response)
