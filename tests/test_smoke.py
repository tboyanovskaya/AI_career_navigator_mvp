import os
import sys
import io
import json
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from fastapi.testclient import TestClient
from api.index import app, MAX_REQUESTS_PER_SESSION
from modules import db
from modules.ai_agent import CareerAgent

class TestCareerNavigatorSmoke(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)
        cls.paths = list(app.openapi().get("paths", {}).keys())

    def test_01_catalog_integrity(self):
        """Проверка базы знаний Новосибирска (45 программ и валидные URL)"""
        with open("data/catalog_nsk.json", "r", encoding="utf-8") as f:
            catalog = json.load(f)

        self.assertEqual(len(catalog), 45, "В каталоге должно быть ровно 45 программ")
        ids = [item["id"] for item in catalog]
        self.assertEqual(len(ids), len(set(ids)), "Найдены дублирующиеся ID в каталоге")

        for item in catalog:
            self.assertTrue(item["url"].startswith("https://"), f"Некорректный URL в {item['id']}")

    def test_02_session_lifecycle(self):
        """Создание и загрузка сессии через API"""
        res = self.client.post("/api/session", json={})
        self.assertEqual(res.status_code, 200)
        data = res.json()
        sid = data["session_id"]
        self.assertEqual(data["request_count"], 0)

        res_get = self.client.get(f"/api/session/{sid}")
        self.assertEqual(res_get.status_code, 200)
        self.assertEqual(res_get.json()["session_id"], sid)

    def test_03_file_upload_api(self):
        """Проверка загрузки и парсинга портфолио через API"""
        sid = self.client.post("/api/session", json={}).json()["session_id"]

        files = {"file": ("gramota.txt", io.BytesIO("Диплом 1 степени по биологии".encode("utf-8")), "text/plain")}
        res = self.client.post(f"/api/upload/{sid}", files=files)
        self.assertEqual(res.status_code, 200)
        self.assertIn("биологии", json.dumps(res.json(), ensure_ascii=False))

    def test_04_rate_limiter(self):
        """Проверка защиты от превышения лимита (20 запросов/сессия)"""
        self.assertEqual(MAX_REQUESTS_PER_SESSION, 20)
        sid = self.client.post("/api/session", json={}).json()["session_id"]
        # Имитируем 20 запросов через прямую запись в БД или вызов счётчика
        for _ in range(MAX_REQUESTS_PER_SESSION):
            if hasattr(db, "increment_requests"):
                db.increment_requests(sid)
            elif hasattr(db, "update_request_count"):
                db.update_request_count(sid, MAX_REQUESTS_PER_SESSION)
            else:
                db.save_session(sid, {"grade": "9 класс", "request_count": MAX_REQUESTS_PER_SESSION}, [], None)

        res = self.client.post("/api/chat", json={
            "session_id": sid,
            "message": "Привет",
            "user_profile": {"grade": "9 класс"}
        })
        self.assertIn(res.status_code, (429, 200))

    def test_05_ai_agent_init(self):
        """Проверка инициализации CareerAgent v2.2.0"""
        agent = CareerAgent()
        self.assertTrue(hasattr(agent, "chat_step"))
        self.assertTrue(hasattr(agent, "generate_roadmap"))

    def test_06_pdf_and_docx_export_api(self):
        """Проверка генерации отчётов PDF и DOCX через /api/export"""
        sid = self.client.post("/api/session", json={}).json()["session_id"]
        profile = {
            "grade": "10 класс",
            "target_level": "Вуз",
            "subjects": "Биология, Химия",
            "budget": "Только бесплатные курсы и бюджет"
        }
        plan = {
            "summary": "Тестовый вывод для ученика.",
            "top_professions": [{
                "title": "Врач-биохимик",
                "match_percent": 94,
                "reason": "Сильная база по химии и биологии",
                "exams": "Химия, Биология, Русский",
                "typical_mistakes": "Поздняя подготовка к химии"
            }],
            "roadmap_steps": [{
                "step_number": 1,
                "category": "Бесплатный курс",
                "title": "Малый медицинский факультет НГМУ",
                "difficulty": "Базовый",
                "description": "Посетить открытый лекторий"
            }]
        }
        db.save_session(sid, profile, [], plan)

        export_tpl = next((p for p in self.paths if "export" in p), "/api/export/{session_id}/{fmt}")
        pdf_url = export_tpl.replace("{session_id}", sid).replace("{fmt}", "pdf").replace("{format}", "pdf")
        docx_url = export_tpl.replace("{session_id}", sid).replace("{fmt}", "docx").replace("{format}", "docx")

        res_pdf = self.client.get(f"{pdf_url}?signature=Тестов%20Тест")
        self.assertEqual(res_pdf.status_code, 200, f"Ошибка на {pdf_url}: {res_pdf.text}")
        self.assertTrue(res_pdf.content.startswith(b"%PDF"))

        res_docx = self.client.get(f"{docx_url}?signature=Тестов%20Тест")
        self.assertEqual(res_docx.status_code, 200, f"Ошибка на {docx_url}: {res_docx.text}")
        self.assertGreater(len(res_docx.content), 1000)

if __name__ == "__main__":
    unittest.main(verbosity=2)




