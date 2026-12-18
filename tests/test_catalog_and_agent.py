import json
from pathlib import Path

import pytest

from api.ai_agent import (
    ALLOWED_DOMAINS,
    ALLOWED_SCOPES,
    SAFE_FALLBACK_URL,
    CareerAgent,
    Profession,
    RoadmapPayload,
    RoadmapStep,
)

CATALOG_PATH = Path(__file__).resolve().parent.parent / "data" / "catalog_nsk.json"


@pytest.fixture(scope="module")
def catalog():
    with CATALOG_PATH.open("r", encoding="utf-8") as f:
        return json.load(f)


# ---------- Каталог ----------

def test_catalog_ids_unique(catalog):
    ids = [e["id"] for e in catalog]
    assert len(ids) == len(set(ids)), "id должны быть уникальными"


def test_catalog_domains_in_whitelist(catalog):
    for e in catalog:
        url = e["url"]
        assert any(d in url for d in ALLOWED_DOMAINS), (
            f"Домен не в ALLOWED_DOMAINS: {e['id']} -> {url}"
        )


def test_catalog_url_status_values(catalog):
    allowed = {"ok", "broken", "root_only"}
    for e in catalog:
        assert e.get("url_status") in allowed, (
            f"Недопустимый url_status у {e['id']}: {e.get('url_status')}"
        )


def test_catalog_broken_has_note(catalog):
    for e in catalog:
        if e.get("url_status") == "broken":
            assert e.get("url_note"), f"У broken-записи {e['id']} нет url_note"


# ---------- Pydantic: профессии ----------

def test_professions_sorted_broad_first():
    payload = RoadmapPayload(
        summary="test",
        skills_radar={
            "IT и данные": 80, "Инженерия и техника": 70,
            "Естественные науки и биомед": 50, "Экономика и управление": 40,
            "Гуманитарные науки и дизайн": 30,
        },
        top_professions=[
            Profession(title="Архивист", match_percent=80, reason="r",
                       exams="История, Русский", typical_mistakes="m",
                       scope="прикладное"),
            Profession(title="История", match_percent=90, reason="r",
                       exams="История, Обществознание, Русский",
                       typical_mistakes="m", scope="широкое"),
            Profession(title="Музейный работник", match_percent=75, reason="r",
                       exams="История, Русский", typical_mistakes="m",
                       scope="прикладное"),
            Profession(title="Педагогическое образование (история)",
                       match_percent=85, reason="r",
                       exams="История, Обществознание, Русский",
                       typical_mistakes="m", scope="широкое"),
            Profession(title="Политолог", match_percent=70, reason="r",
                       exams="История, Обществознание, Русский",
                       typical_mistakes="m", scope="прикладное"),
        ],
        roadmap_steps=[
            RoadmapStep(step_number=1, category="Бесплатный курс",
                        title="Альтаир", difficulty="Базовый",
                        description="Сентябрь–октябрь", url="https://altairdonso.ru"),
            RoadmapStep(step_number=2, category="Олимпиада",
                        title="РСОШ", difficulty="Средний",
                        description="Ноябрь–февраль", url="https://olimpiada.ru"),
            RoadmapStep(step_number=3, category="Вуз / ССУЗ",
                        title="НГУ", difficulty="Продвинутый",
                        description="Июнь–июль", url="https://nsu.ru"),
        ],
    )

    scopes = [p.scope for p in payload.top_professions]
    assert scopes[:2] == ["широкое", "широкое"]
    assert all(s == "прикладное" for s in scopes[2:])
    assert len(payload.top_professions) <= 5


def test_unknown_domain_replaced_with_safe():
    step = RoadmapStep(
        step_number=1, category="Бесплатный курс",
        title="X", difficulty="Базовый",
        description="d", url="https://evil.example.com/page",
    )
    assert step.url == SAFE_FALLBACK_URL


def test_scope_normalized():
    p = Profession(title="X", match_percent=50, reason="r",
                   exams="e", typical_mistakes="m", scope="Широкое ")
    assert p.scope == "широкое"
    p2 = Profession(title="X", match_percent=50, reason="r",
                    exams="e", typical_mistakes="m", scope="неизвестно")
    assert p2.scope is None


# ---------- Агент: broken/root_only в промпте ----------

def test_generate_roadmap_mentions_broken_rule(monkeypatch):
    agent = CareerAgent()
    captured = {}

    def fake_llm(messages, model, temperature=0.4):
        captured["prompt"] = messages[-1]["content"]
        # Возвращаем валидный JSON
        return json.dumps({
            "summary": "ok",
            "skills_radar": {
                "IT и данные": 50, "Инженерия и техника": 50,
                "Естественные науки и биомед": 50,
                "Экономика и управление": 50,
                "Гуманитарные науки и дизайн": 50,
            },
            "top_professions": [
                {"title": "История", "scope": "широкое", "match_percent": 90,
                 "reason": "r", "exams": "История, Обществознание, Русский",
                 "typical_mistakes": "m"},
                {"title": "Архивист", "scope": "прикладное", "match_percent": 80,
                 "reason": "r", "exams": "История, Русский",
                 "typical_mistakes": "m"},
            ],
            "roadmap_steps": [
                {"step_number": 1, "category": "Бесплатный курс",
                 "title": "Альтаир", "difficulty": "Базовый",
                 "description": "Сентябрь–октябрь", "url": "https://altairdonso.ru"},
                {"step_number": 2, "category": "Олимпиада",
                 "title": "РСОШ", "difficulty": "Средний",
                 "description": "Ноябрь–февраль", "url": "https://olimpiada.ru"},
                {"step_number": 3, "category": "Вуз / ССУЗ",
                 "title": "НГУ", "difficulty": "Продвинутый",
                 "description": "Июнь–июль", "url": "https://nsu.ru"},
            ],
        }, ensure_ascii=False)

    agent._call_llm = fake_llm

    agent.generate_roadmap(
        history=[{"role": "user", "content": "люблю историю"}],
        user_profile={"grade": "10 класс", "target_level": "Вуз",
                      "subjects": "история, обществознание"},
        catalog_data=[],
    )

    prompt = captured["prompt"]
    assert 'url_status == "broken"' in prompt
    assert 'url_status == "root_only"' in prompt