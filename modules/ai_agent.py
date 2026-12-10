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
        """Базовый вызов GigaChat API с автоподбором доступной модели и безопасным event loop."""
        if not self.credentials or "your_base64" in self.credentials:
            raise ValueError("Не задан ключ GIGACHAT_CREDENTIALS в файле .env")

        try:
            asyncio.get_event_loop()
        except RuntimeError:
            asyncio.set_event_loop(asyncio.new_event_loop())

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
        """Надежно извлекает JSON из ответа LLM, даже если вокруг есть поясняющий текст."""
        try:
            cleaned = re.sub(r"```json\s*|\s*```", "", raw_text).strip()
            start = cleaned.find("{")
            end = cleaned.rfind("}")
            if start != -1 and end != -1 and end > start:
                cleaned = cleaned[start : end + 1]
            return json.loads(cleaned)
        except Exception as e:
            print(f"[JSON Parse Error]: {e}\nRaw text: {raw_text[:500]}")
            return {
                "summary": "Мы проанализировали твои ответы и подготовили базовый маршрут развития в Новосибирске. Ты можешь отредактировать шаги ниже или пересчитать план с помощью ИИ.",
                "skills_radar": {
                    "IT и данные": 55,
                    "Инженерия и техника": 55,
                    "Естественные науки и биомед": 55,
                    "Экономика и управление": 55,
                    "Гуманитарные науки и дизайн": 55,
                },
                 "top_professions": [
                    {
                        "title": "Специалист на стыке профильных предметов",
                        "match_percent": 82,
                        "reason": "Рекомендуем уточнить ключевые интересы в диалоге и пересчитать траекторию.",
                        "exams": "Зависит от выбранного профиля (ЕГЭ / ОГЭ)",
                        "typical_mistakes": "Выбор направления без предварительного знакомства с реальными задачами профессии.",
                    }
                ],
                "roadmap_steps": [
                    {
                        "step_number": 1,
                        "category": "Бесплатный курс",
                        "title": "Профильные программы РЦ «Альтаир» или Сириус.Курсы (Новосибирск / Онлайн)",
                        "difficulty": "Базовый",
                        "description": "Попробовать бесплатный вводный курс по любимому предмету.",
                    },
                    {
                        "step_number": 2,
                        "category": "Олимпиада",
                        "title": "Всесибирская открытая олимпиада школьников (НГУ)",
                        "difficulty": "Средний",
                        "description": "Участие в отборочном этапе по профильному предмету для получения льгот.",
                    },
                    {
                        "step_number": 3,
                        "category": "Вуз / ССУЗ",
                        "title": "Профильные вузы и колледжи г. Новосибирска",
                        "difficulty": "Продвинутый",
                        "description": "Изучить проходные баллы и посетить день открытых дверей.",
                    },
                ],
            }

    def chat_step(self, history: List[Dict[str, str]], user_profile: Dict[str, Any]) -> str:
        """
        Ведет адаптивное профориентационное интервью (1 вопрос за шаг),
        строго опираясь на выбранные предметы и ответы ученика.
        """
        subjects_str = user_profile.get("subjects")
        subjects_note = (
            f"Ученик отметил любимые предметы: {subjects_str}. Обязательно учитывай ИМЕННО ЭТИ предметы в диалоге!"
            if subjects_str
            else "Любимые предметы пока не указаны — аккуратно выясни, что ученику нравится в школе и вне её."
        )

        portfolio_note = (
            f"Из загруженного портфолио/оценок ученика извлечено: {user_profile.get('portfolio_text')}"
            if user_profile.get("portfolio_text")
            else "Ученик пока не загружал файлы портфолио."
        )
        system_prompt = (
            "Ты — дружелюбный, чуткий и профессиональный ИИ-наставник по профориентации для школьников России (фокус на г. Новосибирск). "
            f"Профиль ученика: класс — {user_profile.get('grade', '9 класс')}, целевой уровень — {user_profile.get('target_level', 'Пока не определился')}, "
            f"бюджет — {user_profile.get('budget', 'Только бесплатные курсы и бюджет')}. "
            f"{subjects_note} {portfolio_note}\n\n"
            "Правила диалога:\n"
            "1. Задавай ТОЛЬКО ОДИН емкий, интересный вопрос за один ответ.\n"
            "2. Никогда не навязывай IT и программирование, если ученик не выбрал информатику/математику или не написал об интересе к технологиям.\n"
            "3. Опирайся на предыдущие ответы ученика: выясни, нравится ли ему работать с людьми, текстами, природой/медициной, творчеством, бизнесом или техникой.\n"
            "4. После 4–5 ответов ученика кратко резюмируй его сильные стороны и предложи нажать кнопку «Сформировать персональную траекторию»."
        )
        safe_history = [m for m in history if m.get("role") in ("user", "assistant")]
        messages = [{"role": "system", "content": system_prompt}] + safe_history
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
        """
        Анализирует диалог, портфолио и кураторский каталог Новосибирска (45+ программ),
        возвращая структурированный JSON строго по профилю ученика.
        """
        catalog_str = json.dumps(catalog_data, ensure_ascii=False)[:25000]
        dialogue_str = "\n".join(
            [f"{m['role']}: {m['content']}" for m in history if m.get("role") in ("user", "assistant")]
        )

        prompt = f"""
    Проанализируй профиль и диалог ученика и составь персонализированную образовательную траекторию.

    КРИТИЧЕСКИ ВАЖНОЕ ПРАВИЛО РАЗНООБРАЗИЯ И ТОЧНОСТИ:
    - Никакого автоматического уклона в IT! Охватывай весь спектр человеческих профессий без ограничений: гуманитарные и социальные науки (филология, лингвистика, история, юриспруденция, психология, педагогика), естественные науки и медицину (биология, химия, физика, география, экология, ветеринария, лечебное дело), инженерию и производство, экономику и управление, культуру и искусство (дизайн, архитектура, журналистика, музыка, театр), спорт, туризм, сервис и прикладные специальности СПО.
    - Подбирай профессии, учебные заведения и курсы СТРОГО В ТОЙ СФЕРЕ, к которой ученик проявил интерес в диалоге, предметах или портфолио.
    - КАТЕГОРИЧЕСКИ ЗАПРЕЩЕНО предлагать IT-профессии и программирование, если ученик не проявлял к ним интерес!

    ДАННЫЕ УЧЕНИКА:
    - Класс: {user_profile.get('grade', '9 класс')}
    - Целевой уровень: {user_profile.get('target_level', 'Пока не определился')}
    - Любимые предметы: {user_profile.get('subjects') or 'не указаны (определи по диалогу)'}
    - Бюджет: {user_profile.get('budget', 'Только бесплатные курсы и бюджет')}
    - Текст из портфолио/оценок: {user_profile.get('portfolio_text') or 'нет'}

    ИСТОРИЯ ДИАЛОГА С УЧЕНИКОМ:
    {dialogue_str}

    СПРАВОЧНИК ПРОГРАММ НОВОСИБИРСКА И ОНЛАЙН-КУРСОВ (используй подходящие по профилю позиции из этого каталога):
    {catalog_str}

    Верни ответ СТРОГО в формате валидного JSON без какого-либо текста до или после JSON, по следующей схеме:
    {{
    "summary": "Персонализированный вывод (2-3 предложения) для ученика и родителей с четкой аргументацией, почему выбрано именно это направление.",
    "skills_radar": {{
        "IT и данные": 0,
        "Инженерия и техника": 0,
        "Естественные науки и биомед": 0,
        "Экономика и управление": 0,
        "Гуманитарные науки и дизайн": 0
    }},
    "top_professions": [
        {{
        "title": "Название профессии 1 (строго по интересам ученика)",
        "match_percent": 92,
        "reason": "Почему подходит именно этому ученику",
        "exams": "Какие предметы ЕГЭ/ОГЭ нужны",
        "typical_mistakes": "1-2 типичные ошибки абитуриентов при выборе этого направления"
        }},
        {{
        "title": "Название профессии 2",
        "match_percent": 87,
        "reason": "Аргументация",
        "exams": "Предметы ЕГЭ/ОГЭ",
        "typical_mistakes": "Типичные ошибки"
        }},
        {{
        "title": "Название профессии 3",
        "match_percent": 81,
        "reason": "Аргументация",
        "exams": "Предметы ЕГЭ/ОГЭ",
        "typical_mistakes": "Типичные ошибки"
        }}
    ],
    "roadmap_steps": [
        {{
        "step_number": 1,
        "category": "Бесплатный курс",
        "title": "Название кружка, курса или проектной смены (г. Новосибирск или онлайн)",
        "difficulty": "Базовый",
        "description": "Что именно сделать в этом учебном году + ссылка или ориентир"
        }}
    ]
    }}

    Требования:
    • В skills_radar поставь высокие баллы (75–95) именно тем сферам, которые соответствуют интересам ученика, и низкие (20–45) остальным.
    • В roadmap_steps добавь 4–5 конкретных шагов. В поле category используй строго одно из трех значений: "Бесплатный курс", "Олимпиада" или "Вуз / ССУЗ". В поле difficulty — строго: "Базовый", "Средний" или "Продвинутый".
    """
        messages = [{"role": "user", "content": prompt}]
        try:
            raw_response = self._call_llm(messages=messages, model=self.pro_model, temperature=0.35)
            return self._parse_json_safely(raw_response)
        except Exception:
            return self._parse_json_safely("")

    def recalculate_plan(
        self,
        current_plan: Dict[str, Any],
        user_edits: str,
        catalog_data: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """
        Пересчитывает существующую траекторию после правок пользователя
        (например: смена вуза на колледж, изменение сложности или пожелания ученика).
        """
        catalog_str = json.dumps(catalog_data, ensure_ascii=False)[:25000]
        plan_str = json.dumps(current_plan, ensure_ascii=False)

        prompt = f"""
Ты — ИИ-методист образовательной траектории (г. Новосибирск).
Ученик отредактировал свой план или ввел пожелание по изменению маршрута. Перестрой roadmap_steps и при необходимости обнови summary, сохранив строго ту же JSON-структуру.
Никакого автоматического уклона в IT — строго следуй профилю ученика и его пожеланию!

ТЕКУЩИЙ ПЛАН (JSON):
{plan_str}

ИЗМЕНЕНИЯ И ПОЖЕЛАНИЯ УЧЕНИКА:
{user_edits}

СПРАВОЧНИК ПРОГРАММ НОВОСИБИРСКА И ОНЛАЙН-КУРСОВ:
{catalog_str}

Верни ТОЛЬКО обновленный валидный JSON без поясняющего текста. В поле category используй только: "Бесплатный курс", "Олимпиада" или "Вуз / ССУЗ". В поле difficulty: "Базовый", "Средний" или "Продвинутый".
"""
        messages = [{"role": "user", "content": prompt}]
        try:
            raw_response = self._call_llm(messages=messages, model=self.pro_model, temperature=0.3)
            updated = self._parse_json_safely(raw_response)
            if "skills_radar" not in updated or not updated["skills_radar"]:
                updated["skills_radar"] = current_plan.get("skills_radar", {})
            return updated
        except Exception:
            return current_plan