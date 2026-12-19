import os
import json
import re
import asyncio
import logging
import threading
import time
from collections import Counter
from typing import List, Dict, Any, Optional, Set, Tuple

from dotenv import load_dotenv
from gigachat import GigaChat
from pydantic import BaseModel, Field, field_validator, ValidationError

load_dotenv()

__version__ = "2.3.1"

logger = logging.getLogger("career_agent")
if not logger.handlers:
    logging.basicConfig(
        level=os.getenv("LOG_LEVEL", "INFO"),
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )

_LLM_LOCK = threading.Lock()

# ============================ КОНСТАНТЫ ============================

MAX_QUESTIONS = 6
MIN_TURNS_BEFORE_EARLY_FINISH = 3

ALLOWED_DOMAINS: Tuple[str, ...] = (
    # вузы и ссузы Новосибирска
    "nsu.ru", "nstu.ru", "nsuada.ru", "nspu.ru", "ngmu.ru", "nsuem.ru",
    "sgugit.ru", "sibstrin.ru", "stu.ru", "sibsutis.ru", "nsau.edu.ru",
    "nke.ru", "natk.ru", "medcol.ru", "ntek-nsk.ru", "npekspo.ru",
    "printcollege.ru", "n-l-i.ru", "nsglinka.ru", "uor-nsk.ru",
    "nkpis.ru", "ranepa.ru", "nso.ru",
    # центры и курсы
    "altairdonso.ru", "kvantorium54.ru", "itcube54.ru", "it-cube54.ru",
    "sirius.online",
    # олимпиады и агрегаторы
    "olimpiada.ru", "ntcontest.ru", "postupi.online", "vuzopedia.ru",
    "hse.ru", "bolshayaperemena.online",
)

SAFE_FALLBACK_URL = "https://olimpiada.ru"

ALLOWED_CATEGORIES = {"Бесплатный курс", "Олимпиада", "Вуз / ССУЗ"}
ALLOWED_DIFFICULTIES = {"Базовый", "Средний", "Продвинутый"}
ALLOWED_SCOPES = {"широкое", "прикладное"}

# Алиасы опечаток, которые допускает модель в названиях полей профессии.
PROFESSION_KEY_ALIASES: Dict[str, str] = {
    "typical_mistаки": "typical_mistakes",   # русские а/и
    "typical_mistaki": "typical_mistakes",
    "typical_mistake": "typical_mistakes",
    "typical_mistakes_": "typical_mistakes",
    "typicalmistakes": "typical_mistakes",
    "ошибки": "typical_mistakes",
    "exam": "exams",
    "exams_": "exams",
    "match_percent_": "match_percent",
    "matchpercent": "match_percent",
}

QUESTION_BANK: Dict[str, List[str]] = {
    "interests": [
        "Какой предмет в школе даётся легче всего?",
        "Чем нравится заниматься в свободное время?",
    ],
    "abilities": [
        "Участвовал(а) в олимпиадах или конкурсах? В каких?",
        "Что получается лучше: считать, писать, рисовать или собирать?",
    ],
    "values": [
        "Что важнее в будущей работе: доход, творчество или стабильность?",
        "Хочешь работать с людьми, техникой или данными?",
    ],
    "format": [
        "Планируешь вуз или колледж?",
        "Учёба только бесплатно или бюджет ограничен?",
    ],
}

SLOT_TO_PROFILE_FIELD: Dict[str, str] = {
    "interests": "subjects",
    "format": "target_level",
}

FINISH_MESSAGE = (
    "Отлично, я всё понял! Нажми зелёную кнопку "
    "«Сформировать персональную траекторию» ниже."
)


# ============================ МЕТРИКИ ============================

class _Metrics:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.counters: Counter = Counter()
        self.reply_words_sum: int = 0
        self.reply_words_count: int = 0

    def inc(self, key: str, delta: int = 1) -> None:
        with self._lock:
            self.counters[key] += delta

    def observe_reply(self, words: int) -> None:
        with self._lock:
            self.reply_words_sum += words
            self.reply_words_count += 1

    def snapshot(self) -> Dict[str, Any]:
        with self._lock:
            data = dict(self.counters)
            data["avg_reply_words"] = (
                round(self.reply_words_sum / self.reply_words_count, 1)
                if self.reply_words_count else 0.0
            )
            total = self.counters.get("dialogues_started", 0)
            finished = self.counters.get("dialogues_finished_within_6", 0)
            data["share_finished_within_6"] = (
                round(finished / total, 3) if total else 0.0
            )
            total_rm = self.counters.get("roadmap_attempts", 0)
            valid_ft = self.counters.get("roadmap_valid_first_try", 0)
            data["roadmap_valid_first_try_rate"] = (
                round(valid_ft / total_rm, 3) if total_rm else 0.0
            )
            return data


METRICS = _Metrics()


# ============================ PYDANTIC-СХЕМЫ ============================

class Profession(BaseModel):
    title: str
    match_percent: int = Field(ge=0, le=100)
    reason: str = ""
    exams: str = "Профильные предметы ЕГЭ / ОГЭ"
    typical_mistakes: str = ""
    scope: Optional[str] = None  # "широкое" | "прикладное"

    @field_validator("scope")
    @classmethod
    def _scope_ok(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        v_lower = v.strip().lower()
        return v_lower if v_lower in ALLOWED_SCOPES else None

    @field_validator("typical_mistakes", mode="before")
    @classmethod
    def _coerce_mistakes(cls, v):
        if v is None:
            return ""
        if isinstance(v, list):
            return "; ".join(str(x) for x in v)
        return str(v)

    @field_validator("reason", "exams", mode="before")
    @classmethod
    def _coerce_str(cls, v, info):
        if v is None:
            return ""
        if isinstance(v, list):
            return "; ".join(str(x) for x in v)
        return str(v)


class RoadmapStep(BaseModel):
    step_number: int = Field(ge=1)
    category: str
    title: str
    difficulty: str
    description: str
    url: str

    @field_validator("category")
    @classmethod
    def _cat_ok(cls, v: str) -> str:
        return v if v in ALLOWED_CATEGORIES else "Бесплатный курс"

    @field_validator("difficulty")
    @classmethod
    def _diff_ok(cls, v: str) -> str:
        return v if v in ALLOWED_DIFFICULTIES else "Средний"

    @field_validator("url")
    @classmethod
    def _url_ok(cls, v: str) -> str:
        v = (v or "").strip()
        if v.startswith("http://"):
            v = "https://" + v[7:]
        if not v.startswith("https://"):
            v = "https://" + v.lstrip("/")
        if not any(domain in v for domain in ALLOWED_DOMAINS):
            logger.info("Неизвестный домен %r заменён на безопасный портал", v)
            return SAFE_FALLBACK_URL
        return v


class RoadmapPayload(BaseModel):
    summary: str
    skills_radar: Dict[str, int]
    top_professions: List[Profession]
    roadmap_steps: List[RoadmapStep]

    @field_validator("skills_radar")
    @classmethod
    def _radar_ok(cls, v: Dict[str, int]) -> Dict[str, int]:
        required = {
            "IT и данные", "Инженерия и техника", "Естественные науки и биомед",
            "Экономика и управление", "Гуманитарные науки и дизайн",
        }
        cleaned: Dict[str, int] = {}
        for k in required:
            try:
                val = int(v.get(k, 50))
            except (TypeError, ValueError):
                val = 50
            cleaned[k] = max(0, min(100, val))
        return cleaned

    @field_validator("top_professions")
    @classmethod
    def _prof_ok(cls, v: List[Profession]) -> List[Profession]:
        if not v:
            raise ValueError("Список профессий пуст")
        def sort_key(p: Profession):
            return 0 if (p.scope or "").lower() == "широкое" else 1
        v_sorted = sorted(v, key=sort_key)
        return v_sorted[:5]

    @field_validator("roadmap_steps")
    @classmethod
    def _steps_ok(cls, v: List[RoadmapStep]) -> List[RoadmapStep]:
        if not v:
            raise ValueError("Список шагов пуст")
        for idx, step in enumerate(v, start=1):
            step.step_number = idx
        return v[:6]


# ============================ АГЕНТ ============================

class CareerAgent:
    def __init__(
        self,
        max_questions: int = MAX_QUESTIONS,
        min_turns_before_early_finish: int = MIN_TURNS_BEFORE_EARLY_FINISH,
    ):
        self.chat_model = "GigaChat-3-Lightning"
        self.pro_model = "GigaChat-3-Pro"
        self.max_questions = max_questions
        self.min_turns_before_early_finish = min_turns_before_early_finish
        print(
            f"[BOOT] CareerAgent v{__version__} loaded, "
            f"max_questions={self.max_questions}",
            flush=True,
        )

    def _call_llm(
        self,
        messages: List[Dict[str, str]],
        model: str,
        temperature: float = 0.4,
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
            raise ValueError("Переменная GIGACHAT_CREDENTIALS не задана в окружении!")

        last_err: Optional[Exception] = None
        for attempt in range(4):
            try:
                with _LLM_LOCK:
                    with GigaChat(
                        credentials=credentials,
                        scope=scope,
                        model=model,
                        verify_ssl_certs=False,
                    ) as giga:
                        response = giga.chat({
                            "messages": messages,
                            "temperature": temperature,
                        })
                        return response.choices[0].message.content
            except Exception as e:
                last_err = e
                err_str = str(e)
                if "429" in err_str or "Too Many Requests" in err_str:
                    if attempt < 3:
                        time.sleep(1.5 * (attempt + 1))
                        continue
                    raise RuntimeError(
                        "ИИ-наставник сейчас отвечает другому ученику. "
                        "Подождите 2–3 секунды и нажмите кнопку ещё раз."
                    )
                raise e
        raise last_err

    # ---------- утилиты ----------

    @staticmethod
    def _count_user_turns(history: List[Dict[str, str]]) -> int:
        return sum(1 for m in history if m.get("role") == "user")

    @staticmethod
    def _collect_asked_questions(history: List[Dict[str, str]]) -> List[str]:
        qs: List[str] = []
        for m in history:
            if m.get("role") == "assistant":
                for sent in re.split(r"[?？]", m.get("content", "")):
                    s = sent.strip()
                    if s:
                        qs.append(s[-80:])
        return qs

    @staticmethod
    def _profile_facts(user_profile: Dict[str, Any]) -> Dict[str, str]:
        facts: Dict[str, str] = {}
        mapping = {
            "grade": "класс",
            "target_level": "цель",
            "subjects": "любимые предметы",
            "budget": "бюджет",
        }
        for field, label in mapping.items():
            val = user_profile.get(field)
            if val:
                facts[label] = str(val)
        portfolio = (user_profile.get("portfolio_text") or "").strip()
        if portfolio:
            facts["портфолио"] = portfolio[:250]
        return facts

    @staticmethod
    def _filled_slots(user_profile: Dict[str, Any]) -> Set[str]:
        filled: Set[str] = set()
        for slot, field in SLOT_TO_PROFILE_FIELD.items():
            if user_profile.get(field):
                filled.add(slot)
        return filled

    @staticmethod
    def _next_unfilled_slot(
        filled: Set[str], asked_questions: List[str]
    ) -> Optional[str]:
        asked_blob = " ".join(asked_questions).lower()
        for slot in QUESTION_BANK:
            if slot in filled:
                continue
            if any(q[:40].lower() in asked_blob for q in QUESTION_BANK[slot]):
                continue
            return slot
        return None

    @staticmethod
    def _shorten_reply(
        text: str,
        max_sentences: int = 2,
        max_words: int = 35,
    ) -> str:
        original = text

        text = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
        text = re.sub(r"\*(.+?)\*", r"\1", text)
        text = re.sub(r"`(.+?)`", r"\1", text)
        text = re.sub(r"^#+\s*", "", text, flags=re.M)

        text = re.sub(
            r"[\U0001F300-\U0001FAFF\U00002600-\U000027BF\U0001F000-\U0001F2FF]",
            "",
            text,
        )
        text = re.sub(r"\s+", " ", text).strip()
        text = re.sub(r"(^|\n)\s*[\-\*\d\.\)]+\s*", " ", text)

        if not text:
            return ""

        sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]
        if not sentences:
            return ""

        questions = [s for s in sentences if "?" in s or "？" in s]
        statements = [s for s in sentences if s not in questions]

        if questions:
            q = questions[-1]
            first_q = q.find("?")
            if first_q != -1 and q.count("?") > 1:
                q = q[: first_q + 1]
            q_words = q.split()
            if len(q_words) > 20:
                q = " ".join(q_words[:20]).rstrip(",;:") + "?"
        else:
            q = ""

        body = statements[0] if statements else ""
        body_words = body.split()
        if len(body_words) > 12:
            body = " ".join(body_words[:12]).rstrip(",;:") + "…"

        out = (body + " " + q).strip() if body and q else (q or body)

        words = out.split()
        if len(words) > max_words:
            out = " ".join(words[:max_words]).rstrip(",;:") + "…"

        if out != original.strip():
            logger.debug("Sanitized reply: %r -> %r", original[:120], out[:120])
        return out

    # ---------- парсинг JSON ----------

    @staticmethod
    def _extract_json(raw_text: str) -> Optional[str]:
        cleaned = re.sub(r"```json\s*|\s*```", "", raw_text).strip()
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start != -1 and end != -1 and end > start:
            return cleaned[start : end + 1]
        return None

    @staticmethod
    def _clean_trailing_commas(candidate: str) -> str:
        return re.sub(r",\s*([}\]])", r"\1", candidate)

    @staticmethod
    def _normalize_raw_data(data: Dict[str, Any]) -> Dict[str, Any]:
        """Чинит опечатки модели в названиях полей профессий и подставляет дефолты."""
        profs = data.get("top_professions")
        if isinstance(profs, list):
            for p in profs:
                if not isinstance(p, dict):
                    continue
                for wrong, right in PROFESSION_KEY_ALIASES.items():
                    if wrong in p and right not in p:
                        p[right] = p.pop(wrong)
                p.setdefault("typical_mistakes", "")
                p.setdefault("reason", "")
                p.setdefault("exams", "Профильные предметы ЕГЭ / ОГЭ")
        return data

    def _parse_and_validate(self, raw_text: str) -> Optional[RoadmapPayload]:
        candidate = self._extract_json(raw_text)
        if not candidate:
            logger.warning("JSON не найден в ответе LLM: %s", raw_text[:300])
            return None
        candidate = self._clean_trailing_commas(candidate)
        try:
            data = json.loads(candidate)
        except json.JSONDecodeError as e:
            logger.warning("JSON Decode Error: %s | raw=%s", e, raw_text[:300])
            return None
        try:
            data = self._normalize_raw_data(data)
            return RoadmapPayload(**data)
        except ValidationError as e:
            logger.warning("Валидация схемы не прошла: %s", e.errors()[:3])
            return None

    @staticmethod
    def _fallback_roadmap() -> Dict[str, Any]:
        payload = RoadmapPayload(
            summary=(
                "Предварительный маршрут сформирован. Рекомендуем уточнить детали "
                "профиля или нажать «Пересчитать план с ИИ»."
            ),
            skills_radar={
                "IT и данные": 50, "Инженерия и техника": 50,
                "Естественные науки и биомед": 50,
                "Экономика и управление": 50,
                "Гуманитарные науки и дизайн": 50,
            },
            top_professions=[
                Profession(
                    title="Специалист по выбранному профилю",
                    match_percent=85,
                    reason="На основе указанных предметов и интересов.",
                    exams="Профильные предметы ЕГЭ / ОГЭ",
                    typical_mistakes=(
                        "Поздний выбор экзаменов и пропуск отборочных этапов "
                        "олимпиад осенью."
                    ),
                    scope="широкое",
                )
            ],
            roadmap_steps=[
                RoadmapStep(
                    step_number=1, category="Бесплатный курс",
                    title="Региональный центр «Альтаир» — профильные программы (Осень)",
                    difficulty="Базовый",
                    description=(
                        "Сентябрь–октябрь: подать заявку на профильную смену "
                        "или кружок."
                    ),
                    url="https://altairdonso.ru",
                ),
                RoadmapStep(
                    step_number=2, category="Олимпиада",
                    title="Перечневая олимпиада школьников РСОШ (Осень–Зима)",
                    difficulty="Средний",
                    description=(
                        "Ноябрь–февраль: участие в отборочном и заключительном "
                        "этапах."
                    ),
                    url="https://olimpiada.ru",
                ),
                RoadmapStep(
                    step_number=3, category="Вуз / ССУЗ",
                    title="Профильный вуз или колледж Новосибирска (Весна–Лето)",
                    difficulty="Продвинутый",
                    description=(
                        "Март–июль: день открытых дверей, сбор портфолио "
                        "и подача документов."
                    ),
                    url="https://nsu.ru",
                ),
            ],
        )
        return payload.model_dump()

    # ---------- ДИАЛОГ ----------

    def chat_step(
        self,
        history: List[Dict[str, str]],
        user_profile: Dict[str, Any],
        filled_slots: Optional[Set[str]] = None,
    ) -> str:
        turns = self._count_user_turns(history)
        print(
            f"[CHAT] turns={turns}, max={self.max_questions}, "
            f"history_len={len(history)}",
            flush=True,
        )

        facts = self._profile_facts(user_profile)
        asked = self._collect_asked_questions(history)

        if turns >= self.max_questions:
            METRICS.inc("dialogues_finished_within_6")
            print("[CHAT] finish: turns >= max_questions", flush=True)
            return FINISH_MESSAGE

        filled = (
            filled_slots
            if filled_slots is not None
            else self._filled_slots(user_profile)
        )
        profile_ready = all(
            user_profile.get(f) for f in ("grade", "target_level", "subjects")
        )
        if profile_ready and turns >= self.min_turns_before_early_finish:
            METRICS.inc("dialogues_finished_within_6")
            print("[CHAT] finish: profile_ready + turns >= min", flush=True)
            return FINISH_MESSAGE

        remaining = self.max_questions - turns
        next_slot = self._next_unfilled_slot(filled, asked)
        slot_hint = ""
        if next_slot:
            slot_hint = (
                f"Следующий незакрытый слой: {next_slot}. "
                f"Пример вопроса (можно переформулировать под контекст): "
                f"«{QUESTION_BANK[next_slot][0]}»."
            )

        facts_block = (
            "\n".join(f"- {k}: {v}" for k, v in facts.items())
            if facts else "- профиль пока пуст"
        )
        asked_block = (
            "\n".join(f"- {q}" for q in asked[-6:])
            if asked else "- (вопросов ещё не было)"
        )

        system_prompt = (
            "Ты — дружелюбный ИИ-наставник по профориентации для школьника из "
            "Новосибирска.\n"
            "Твоя задача — за 1–2 коротких реплики понять интересы ученика "
            "и НЕ повторяться.\n\n"
            f"УЖЕ ИЗВЕСТНО ИЗ ПРОФИЛЯ (НЕ СПРАШИВАЙ ЭТО СНОВА):\n{facts_block}\n\n"
            f"ВОПРОСЫ, КОТОРЫЕ ТЫ УЖЕ ЗАДАВАЛ (НЕ ПОВТОРЯЙ):\n{asked_block}\n\n"
            f"{slot_hint}\n\n"
            f"ОСТАЛОСЬ ХОДОВ ДО АВТОЗАВЕРШЕНИЯ: {remaining}\n\n"
            "ФОРМАТ ОТВЕТА — СТРОГО:\n"
            "• Ровно ОДНО короткое предложение-поддержка (до 12 слов).\n"
            "• Затем ровно ОДИН вопрос (до 15 слов), который НЕ дублирует "
            "известное и заданное.\n"
            "• Итого: не больше 2 предложений и 35 слов.\n"
            "• Без списков, без цифр 1) 2) 3), без канцелярита.\n"
            "• КАТЕГОРИЧЕСКИ ЗАПРЕЩЕНО называть конкретные профессии, вузы, "
            "колледжи, курсы или города. Твоя задача — только задавать вопросы "
            "о предметах, интересах, формате работы и ценностях.\n"
            "• НЕ объясняй, что такое профессия, не рассказывай про неё. "
            "Ты не справочник, ты наставник, который задаёт вопросы.\n"
            "• Если remaining == 0 — вместо вопроса напиши: "
            "«Отлично, я всё понял! Нажми зелёную кнопку "
            "«Сформировать персональную траекторию» ниже.»\n"
            "• Если все ключевые факты (класс, цель, любимые предметы) уже "
            "известны — задай один уточняющий вопрос про формат работы "
            "и предложи перейти к плану.\n\n"
            "ПРИМЕР ХОРОШЕГО ОТВЕТА:\n"
            "«Классно, что тебе нравится биология! А что ближе: медицина "
            "или экология?»\n\n"
            "ПРИМЕР ПЛОХОГО ОТВЕТА (ТАК НЕЛЬЗЯ):\n"
            "«Системный аналитик — это специалист, который разбивает задачи "
            "на части. Он работает с данными и требованиями. В Новосибирске "
            "учат в НГУЭУ. Хочешь узнать про аналитика данных?»\n\n"
            "ПРАВИЛЬНЫЙ ОТВЕТ НА ТОТ ЖЕ ВОПРОС:\n"
            "«Отличный выбор! А что тебе ближе: работать с людьми или "
            "с данными?»"
        )

        raw = self._call_llm(
            [{"role": "system", "content": system_prompt}] + history,
            model=self.chat_model,
            temperature=0.1,
        )
        if "?" not in raw and "？" not in raw and remaining > 1:
            fallback_q = QUESTION_BANK.get(
                next_slot or "interests",
                ["А что тебе нравится в этом больше всего?"]
            )[0]
            raw = f"{raw.strip()} {fallback_q}"
        reply = self._shorten_reply(raw, max_sentences=2, max_words=35)
        print(
            f"[CHAT] reply_words={len(reply.split())}, "
            f"preview={reply[:100]!r}",
            flush=True,
        )
        METRICS.observe_reply(len(reply.split()))
        return reply

    # ---------- ГЕНЕРАЦИЯ МАРШРУТА ----------

    def generate_roadmap(
        self,
        history: List[Dict[str, str]],
        user_profile: Dict[str, Any],
        catalog_data: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        METRICS.inc("roadmap_attempts")
        trimmed_catalog = catalog_data[:30]
        catalog_str = json.dumps(trimmed_catalog, ensure_ascii=False)[:12000]
        dialogue_str = "\n".join(
            [f"{m['role']}: {m['content']}" for m in history]
        )
        grade = user_profile.get("grade", "9 класс")
        target = user_profile.get("target_level", "Пока не определился")

        prompt = f"""
Ты — опытный методист образовательной траектории для школьников г. Новосибирска.
Составь персональный маршрут развития строго под профиль ученика.

МЕТОДИЧЕСКИЕ И ЛОГИЧЕСКИЕ ПРАВИЛА (ОБЯЗАТЕЛЬНО):
1. СФЕРА: Подбирай профессии, олимпиады и вузы СТРОГО по предметам и интересам
   ученика (только г. Новосибирск и всероссийские онлайн-ресурсы, никаких
   других городов).
2. ВОЗРАСТ И КЛАСС ({grade}, цель: {target}):
   • Если ученик в 10 или 11 классе и цель «Вуз» (или «Пока не определился») —
     НИКОГДА не предлагай ему колледж (ССУЗ) перед вузом! Сразу выстраивай
     путь в ВУЗ.
   • Колледж (ССУЗ) предлагай ТОЛЬКО если ученик в 8–9 классе ИЛИ явно выбрал
     цель «ССУЗ (Колледж)».
   • Никогда не ставь один вуз после другого вуза!
3. КАЛЕНДАРНЫЙ ТАЙМЛАЙН ПО СЕЗОНАМ УЧЕБНОГО ГОДА (в поле description каждого
   шага обязательно указывай период):
   • Шаг 1 (Сентябрь – Октябрь): старт бесплатных профильных курсов/кружков
     и регистрация на отборочные туры олимпиад.
   • Шаг 2 (Ноябрь – Февраль): участие в отборочных и заключительных этапах
     олимпиад РСОШ/ВсОШ, пробные ЕГЭ/ОГЭ.
   • Шаг 3 (Март – Май): дни открытых дверей в вузах/ссузах Новосибирска,
     финальный выбор предметов ЕГЭ/ОГЭ, сбор портфолио.
   • Шаг 4–5 (Июнь – Июль): стратегия «План А + План Б» — подача документов.
4. ССЫЛКИ (url): Используй ТОЛЬКО точные корневые ссылки из справочника ниже.
   Если у записи url_status == "broken" — НЕ включай её в roadmap_steps.
   Если url_status == "root_only" — можно включить, но в description укажи,
   что точная страница может быть не найдена (ищи раздел на портале).
5. ПРОФЕССИИ — ДВА СЛОЯ (строго):
   Включи РОВНО 4–5 профессий:
   • Слой «широкое» (2 профессии) — базовые направления подготовки.
   • Слой «прикладное» (2–3 профессии) — конкретные роли.
   Для каждой профессии в поле "scope" укажи строго "широкое" или "прикладное".
   В поле "exams" перечисли конкретные предметы ЕГЭ/ОГЭ через запятую.
   Если ученик указал историю/обществознание — включи направления: «История»,
   «Политология», «Педагогическое образование (история)».

ДАННЫЕ УЧЕНИКА:
• Класс: {grade}
• Целевой уровень: {target}
• Любимые предметы: {user_profile.get('subjects') or 'определи из диалога'}
• Бюджет: {user_profile.get('budget')}
• Портфолио: {user_profile.get('portfolio_text') or 'нет'}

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
      "title": "Профессия 1 (широкая)",
      "scope": "широкое",
      "match_percent": 92,
      "reason": "Аргументация",
      "exams": "История, Обществознание, Русский язык",
      "typical_mistakes": "Конкретные ошибки абитуриентов"
    }}
  ],
  "roadmap_steps": [
    {{
      "step_number": 1,
      "category": "Бесплатный курс",
      "title": "Конкретное название курса, олимпиады или вуза/ссуза",
      "difficulty": "Базовый",
      "description": "Сентябрь–октябрь: конкретное действие",
      "url": "https://..."
    }}
  ]
}}

Category: только "Бесплатный курс", "Олимпиада" или "Вуз / ССУЗ".
Difficulty: только "Базовый", "Средний" или "Продвинутый".
"""
        raw = self._call_llm(
            [{"role": "user", "content": prompt}], self.pro_model, 0.3
        )
        parsed = self._parse_and_validate(raw)
        if parsed is not None:
            METRICS.inc("roadmap_valid_first_try")
            return parsed.model_dump()

        logger.info("generate_roadmap: retry после невалидного ответа.")
        retry_prompt = (
            "Предыдущий ответ не прошёл валидацию JSON. Верни ТОЛЬКО валидный "
            "JSON строго по схеме выше. Проверь, что:\n"
            "- skills_radar содержит ровно 5 ключей и значения 0..100;\n"
            "- top_professions: 4–5 элементов, match_percent 0..100, "
            "у каждой указан scope (широкое/прикладное);\n"
            "- roadmap_steps: 3–6 элементов, category и difficulty из допустимых, "
            "url — https:// с доменом из белого списка;\n"
            "- step_number отсортирован по возрастанию;\n"
            "- ВАЖНО: поле ошибок называется строго 'typical_mistakes' (только "
            "латиница, без русских букв 'а' и 'и'). Не пиши 'typical_mistаки' "
            "или 'typical_mistaki'. Проверь все поля профессии: title, "
            "match_percent, reason, exams, typical_mistakes, scope.\n\n"
            "Исходный запрос:\n" + prompt
        )
        raw2 = self._call_llm(
            [{"role": "user", "content": retry_prompt}], self.pro_model, 0.2
        )
        parsed2 = self._parse_and_validate(raw2)
        if parsed2 is not None:
            return parsed2.model_dump()

        logger.error("Не удалось получить валидный roadmap после retry.")
        METRICS.inc("roadmap_fallback")
        return self._fallback_roadmap()

    # ---------- ПЕРЕСЧЁТ ПЛАНА ----------

    @staticmethod
    def _step_titles(plan: Dict[str, Any]) -> Set[str]:
        return {
            str(s.get("title", "")).strip().lower()
            for s in plan.get("roadmap_steps", [])
        }

    def recalculate_plan(
        self,
        current_plan: Dict[str, Any],
        user_edits: str,
        user_profile: Dict[str, Any],
        catalog_data: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        trimmed_catalog = catalog_data[:25]
        catalog_str = json.dumps(trimmed_catalog, ensure_ascii=False)[:10000]
        plan_str = json.dumps(current_plan, ensure_ascii=False)
        grade = user_profile.get("grade", "9 класс")
        target = user_profile.get("target_level", "Пока не определился")
        budget = user_profile.get("budget", "Только бесплатные курсы и бюджет")

        prompt = f"""
Ты — методист образовательной траектории (г. Новосибирск).
Пользователь попросил обновить и дополнить его образовательный маршрут.

ОБЯЗАТЕЛЬНОЕ ТРЕБОВАНИЕ:
Ты ДОЛЖЕН реально изменить и дополнить список `roadmap_steps` — добавить
1–2 новых конкретных шага (олимпиады, курсы, программы) по запросу ученика
либо заменить неподходящие шаги на новые (с указанием сезонов учебного года
в description). Обнови `summary` под эти изменения.

Условия:
• Класс: {grade}, цель: {target}, бюджет: {budget}.
• Сохраняй ту же сферу интересов ученика (только г. Новосибирск и онлайн).
• В поле url используй ТОЛЬКО проверенные корневые ссылки из справочника
  без выдуманных путей.
• Категории: "Бесплатный курс", "Олимпиада", "Вуз / ССУЗ".
• Сложность: "Базовый", "Средний", "Продвинутый".
• Профессии: сохраняй разделение на "широкое" и "прикладное" (поле scope).
• Если у записи каталога url_status == "broken" — не используй её.

ТЕКУЩИЙ ПЛАН (JSON):
{plan_str}

ЗАПРОС НА ИЗМЕНЕНИЕ ОТ ПОЛЬЗОВАТЕЛЯ:
{user_edits}

СПРАВОЧНИК:
{catalog_str}

Верни ТОЛЬКО обновленный валидный JSON той же структуры.
"""
        raw = self._call_llm(
            [{"role": "user", "content": prompt}], self.pro_model, 0.45
        )
        parsed = self._parse_and_validate(raw)
        if parsed is not None:
            new_titles = self._step_titles(parsed.model_dump())
            old_titles = self._step_titles(current_plan)
            if new_titles != old_titles:
                return parsed.model_dump()
            logger.info("recalculate_plan: набор шагов не изменился, делаем retry.")

        retry_prompt = (
            "Твой предыдущий ответ НЕ изменил список шагов. "
            "Добавь минимум один НОВЫЙ шаг (олимпиада, курс или программа), "
            "которого не было в текущем плане, и обнови summary.\n\n"
            "ТЕКУЩИЙ ПЛАН:\n" + plan_str + "\n\n"
            "ЗАПРОС ПОЛЬЗОВАТЕЛЯ:\n" + user_edits + "\n\n"
            "СПРАВОЧНИК:\n" + catalog_str + "\n\n"
            "Верни только валидный JSON той же структуры."
        )
        raw2 = self._call_llm(
            [{"role": "user", "content": retry_prompt}], self.pro_model, 0.5
        )
        parsed2 = self._parse_and_validate(raw2)
        if parsed2 is not None:
            return parsed2.model_dump()

        logger.error("recalculate_plan: не удалось получить валидный план.")
        return current_plan