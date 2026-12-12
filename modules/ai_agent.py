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
        self.chat_model = "GigaChat-3-Lightning"
        self.pro_model = "GigaChat-3-Pro"

    def _call_llm(
        self,
        messages: List[Dict[str, str]],
        model: str,
        temperature: float = 0.4,
        max_tokens: int = 1500,
    ) -> str:
        try:
            asyncio.get_event_loop()
        except RuntimeError:
            asyncio.set_event_loop(asyncio.new_event_loop())

        credentials = os.getenv("GIGACHAT_CREDENTIALS", "").strip()
        if credentials.startswith("Basic "):
            credentials = credentials.replace("Basic ", "", 1).strip()
        scope = os.getenv("GIGACHAT_SCOPE", "GIGACHAT_API_PERS").strip()

        if not credentials:
            raise ValueError("Переменная GIGACHAT_CREDENTIALS не задана в настройках окружения!")

        with GigaChat(
            credentials=credentials,
            scope=scope,
            model=model,
            verify_ssl_certs=False,
            temperature=temperature,
            max_tokens=max_tokens,
        ) as giga:
            response = giga.chat({"messages": messages})
            return response.choices[0].message.content

    def _parse_json_safely(self, raw_text: str) -> Dict[str, Any]:
        try:
            cleaned = re.sub(r"```json\s*|\s*```", "", raw_text).strip()
            start = cleaned.find("{")
            end = cleaned.rfind("}")
            if start != -1 and end != -1 and end > start:
                cleaned = cleaned[start : end + 1]
            return json.loads(cleaned)
        except Exception as e:
            print(f"[JSON Parse Error]: {e}\nRaw: {raw_text[:400]}")
            return {
                "summary": "Предварительный маршрут сформирован. Рекомендуем уточнить детали профиля или нажать «Пересчитать план с ИИ».",
                "skills_radar": {
                    "IT и данные": 50,
                    "Инженерия и техника": 50,
                    "Естественные науки и биомед": 50,
                    "Экономика и управление": 50,
                    "Гуманитарные науки и дизайн": 50,
                },
                "top_professions": [
                    {
                        "title": "Специалист по выбранному профилю",
                        "match_percent": 85,
                        "reason": "На основе указанных предметов и интересов.",
                        "exams": "Профильные предметы ЕГЭ / ОГЭ",
                        "typical_mistakes": "Поздний выбор экзаменов и пропуск отборочных этапов олимпиад осенью.",
                    }
                ],
                "roadmap_steps": [
                    {
                        "step_number": 1,
                        "category": "Бесплатный курс",
                        "title": "Региональный центр «Альтаир» — профильные программы (Новосибирск)",
                        "difficulty": "Базовый",
                        "description": "Подать заявку на профильную смену или кружок в Новосибирске.",
                        "url": "https://altairdonso.ru",
                    }
                ],
            }

    def chat_step(self, history: List[Dict[str, str]], user_profile: Dict[str, Any]) -> str:
        subjects_str = user_profile.get("subjects")
        subjects_note = (
            f"Любимые предметы: {subjects_str}."
            if subjects_str
            else "Любимые предметы пока не выбраны."
        )
        portfolio_note = (
            f"Из портфолио ученика: {user_profile.get('portfolio_text')[:400]}"
            if user_profile.get("portfolio_text")
            else ""
        )

        system_prompt = (
            "Ты — дружелюбный ИИ-наставник для школьника (г. Новосибирск). "
            f"Профиль: {user_profile.get('grade', '9 класс')}, цель: {user_profile.get('target_level', 'Пока не определился')}. "
            f"{subjects_note} {portfolio_note}\n\n"
            "СТРОГИЕ ПРАВИЛА ОТВЕТА (НАРУШАТЬ ЗАПРЕЩЕНО):\n"
            "1. Отвечай ОЧЕНЬ КОРОТКО: максимум 2–3 простых предложения (не больше 40 слов).\n"
            "2. ЗАПРЕЩЕНО писать списки, пункты (1, 2, 3), перечислять вузы, колледжи или другие города (например, Томск) — весь подбор вузов Новосибирска будет на следующем шаге!\n"
            "3. Пиши простым, живым языком без сложных терминов и канцелярита.\n"
            "4. Структура твоего ответа: 1 короткая поддерживающая фраза + 1 понятный уточняющий вопрос об интересах или формате работы.\n"
            "5. Если ученик ответил уже 3–4 раза, коротко похвали и напиши: «Отлично, я всё понял! Нажми зелёную кнопку «Сформировать персональную траекторию» ниже»."
        )
        return self._call_llm(
            [{"role": "system", "content": system_prompt}] + history,
            model=self.chat_model,
            temperature=0.5,
            max_tokens=160,
        )

    def generate_roadmap(
        self,
        history: List[Dict[str, str]],
        user_profile: Dict[str, Any],
        catalog_data: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        catalog_str = json.dumps(catalog_data, ensure_ascii=False)[:7500]
        dialogue_str = "\n".join([f"{m['role']}: {m['content']}" for m in history])
        grade = user_profile.get("grade", "9 класс")
        target = user_profile.get("target_level", "Пока не определился")

        prompt = f"""
Ты — методист образовательной траектории для школьников г. Новосибирска.
Составь персональный маршрут развития строго под профиль ученика.

ЖЕСТКИЕ ПРАВИЛА (ОБЯЗАТЕЛЬНО К ВЫПОЛНЕНИЮ):
1. СФЕРА: Подбирай профессии, олимпиады и вузы СТРОГО по предметам и интересам ученика (только г. Новосибирск и всероссийские онлайн-ресурсы, никаких других городов вроде Томска).
2. ВОЗРАСТ И КЛАСС ({grade}, цель: {target}):
   - Если ученик в 10 или 11 классе и цель «Вуз» (или «Пока не определился») — НИКОГДА не предлагай ему колледж (ССУЗ) перед вузом! Сразу выстраивай путь в ВУЗ: профильные курсы -> перечневая олимпиада -> поступление в Вуз.
   - Колледж (ССУЗ) предлагай ТОЛЬКО если ученик в 8–9 классе ИЛИ явно выбрал цель «ССУЗ (Колледж)».
   - Никогда не ставь один вуз после другого вуза!
3. ПРАВИЛО ДЛЯ ССЫЛОК (`url`) — ЧТОБЫ НЕ БЫЛО ОШИБОК 404:
   - НИКОГДА не выдумывай длинные внутренние URL-пути!
   - Используй ТОЛЬКО точные корневые ссылки из справочника ниже (например, https://nsu.ru, https://nstu.ru, https://nsuada.ru, https://nspu.ru, https://ngmu.ru, https://nsuem.ru, https://altairdonso.ru, https://sirius.online, https://olimpiada.ru, https://ntcontest.ru).
4. КОНКРЕТИКА: Указывай точное название олимпиады из перечня РСОШ или Минпросвещения по профилю ученика.

ДАННЫЕ УЧЕНИКА:
- Класс: {grade}
- Целевой уровень: {target}
- Любимые предметы: {user_profile.get('subjects') or 'определи из диалога'}
- Бюджет: {user_profile.get('budget')}
- Портфолио: {user_profile.get('portfolio_text') or 'нет'}

ДИАЛОГ:
{dialogue_str}

СПРАВОЧНИК НОВОСИБИРСКА:
{catalog_str}

Верни СТРОГО валидный JSON без пояснений:
{{
  "summary": "2-3 предложения с аргументацией выбора под профиль ученика.",
  "skills_radar": {{
    "IT и данные": 0,
    "Инженерия и техника": 0,
    "Естественные науки и биомед": 0,
    "Экономика и управление": 0,
    "Гуманитарные науки и дизайн": 0
  }},
  "top_professions": [
    {{
      "title": "Профессия 1",
      "match_percent": 92,
      "reason": "Аргументация",
      "exams": "Конкретные предметы ЕГЭ/ОГЭ или творческий конкурс",
      "typical_mistakes": "Конкретные ошибки абитуриентов именно этой специальности"
    }}
  ],
  "roadmap_steps": [
    {{
      "step_number": 1,
      "category": "Бесплатный курс",
      "title": "Конкретное название курса, олимпиады РСОШ или вуза/ссуза Новосибирска",
      "difficulty": "Базовый",
      "description": "Конкретное действие на учебный год",
      "url": "https://..."
    }}
  ]
}}
Включи 3 профессии и 4–5 логично выстроенных шагов. Category: только "Бесплатный курс", "Олимпиада" или "Вуз / ССУЗ". Difficulty: только "Базовый", "Средний" или "Продвинутый".
"""
        raw = self._call_llm(
            [{"role": "user", "content": prompt}],
            self.pro_model,
            temperature=0.3,
            max_tokens=2000,
        )
        return self._parse_json_safely(raw)

    def recalculate_plan(
        self,
        current_plan: Dict[str, Any],
        user_edits: str,
        user_profile: Dict[str, Any],
        catalog_data: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        catalog_str = json.dumps(catalog_data, ensure_ascii=False)[:6000]
        plan_str = json.dumps(current_plan, ensure_ascii=False)
        grade = user_profile.get("grade", "9 класс")
        target = user_profile.get("target_level", "Пока не определился")
        budget = user_profile.get("budget", "Только бесплатные курсы и бюджет")

        prompt = f"""
Ты — методист образовательной траектории (г. Новосибирск).
Пользователь попросил обновить и дополнить его образовательный маршрут!

ОБЯЗАТЕЛЬНОЕ ТРЕБОВАНИЕ:
Ты ДОЛЖЕН реально изменить и дополнить список `roadmap_steps` (добавить 1–2 новых конкретных шага, олимпиады или программы по запросу ученика, либо заменить неподходящие шаги на новые) и обновить `summary` под эти изменения! Не возвращай старый список без изменений.

Условия:
- Класс: {grade}, цель: {target}, бюджет: {budget}.
- Сохраняй ту же сферу интересов ученика (только г. Новосибирск и онлайн).
- В поле `url` используй ТОЛЬКО проверенные корневые ссылки (https://nsuada.ru, https://nsu.ru, https://nstu.ru, https://nspu.ru, https://ngmu.ru, https://nsuem.ru, https://altairdonso.ru, https://sirius.online, https://olimpiada.ru) без выдуманных длинных путей!

ТЕКУЩИЙ ПЛАН (JSON):
{plan_str}

ЗАПРОС НА ИЗМЕНЕНИЕ ОТ ПОЛЬЗОВАТЕЛЯ:
{user_edits}

СПРАВОЧНИК:
{catalog_str}

Верни ТОЛЬКО обновленный валидный JSON той же структуры.
"""
        raw = self._call_llm(
            [{"role": "user", "content": prompt}],
            self.pro_model,
            temperature=0.45,
            max_tokens=2000,
        )
        return self._parse_json_safely(raw)