#!/usr/bin/env python3
"""
Проверяет доступность ссылок в data/catalog_nsk.json и обновляет поле url_status.

Логика:
- HEAD-запрос с таймаутом 7 секунд и follow_redirects.
- 200–399  -> "ok"
- 400–599 или исключение -> "broken"
- Если в записи уже стоит "root_only" и URL ведёт на корень портала (nso.ru) -> оставляем "root_only".
- Поле url_note для broken заполняется подсказкой, если его не было.

Запуск:
    python scripts/check_catalog_links.py
    python scripts/check_catalog_links.py --dry-run   # только показать, не писать
"""

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any, Dict, List

import requests

CATALOG_PATH = Path(__file__).resolve().parent.parent / "data" / "catalog_nsk.json"

ROOT_ONLY_DOMAINS = ("nso.ru", "nstu.ru", "nsu.ru")

BROKEN_NOTE_DEFAULT = (
    "Сайт временно недоступен — уточните в приёмной комиссии или на портале ведомства"
)
ROOT_ONLY_NOTE_DEFAULT = "Искать нужный раздел на портале организации"


def check_url(url: str, timeout: int = 7) -> int:
    """Возвращает HTTP-статус или 0 при ошибке сети."""
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (compatible; CareerNavigatorLinkChecker/1.0; "
            "+https://aicareernavigatormvp.vercel.app)"
        )
    }
    try:
        r = requests.head(url, timeout=timeout, allow_redirects=True, headers=headers)
        if r.status_code == 405:  # HEAD не поддерживается — пробуем GET
            r = requests.get(url, timeout=timeout, allow_redirects=True, headers=headers)
        return r.status_code
    except requests.RequestException:
        return 0


def classify(entry: Dict[str, Any], status: int) -> str:
    url = entry.get("url", "")
    prev_status = entry.get("url_status")

    # Если запись уже помечена как root_only и ведёт на корень портала — не трогаем
    if prev_status == "root_only" and any(d in url for d in ROOT_ONLY_DOMAINS):
        return "root_only"

    if 200 <= status < 400:
        return "ok"
    return "broken"


def process(dry_run: bool = False) -> int:
    if not CATALOG_PATH.exists():
        print(f"[ERROR] Каталог не найден: {CATALOG_PATH}", file=sys.stderr)
        return 2

    with CATALOG_PATH.open("r", encoding="utf-8") as f:
        catalog: List[Dict[str, Any]] = json.load(f)

    changed = 0
    report: List[Dict[str, Any]] = []

    for entry in catalog:
        url = entry.get("url", "")
        if not url:
            entry["url_status"] = "broken"
            entry["url_note"] = entry.get("url_note") or "URL не указан в каталоге"
            report.append({"id": entry.get("id"), "url": url, "status": 0, "new": "broken"})
            continue

        status = check_url(url)
        new_status = classify(entry, status)

        old_status = entry.get("url_status")
        if new_status != old_status:
            changed += 1
            entry["url_status"] = new_status
            if new_status == "broken" and not entry.get("url_note"):
                entry["url_note"] = BROKEN_NOTE_DEFAULT
            if new_status == "ok":
                entry["url_note"] = None

        if new_status == "root_only" and not entry.get("url_note"):
            entry["url_note"] = ROOT_ONLY_NOTE_DEFAULT

        report.append(
            {
                "id": entry.get("id"),
                "url": url,
                "http": status,
                "old": old_status,
                "new": new_status,
            }
        )
        time.sleep(0.3)  # вежливая пауза между запросами

    # Печатаем отчёт
    print(f"{'ID':<8} {'HTTP':<6} {'OLD':<10} {'NEW':<10} URL")
    for r in report:
        print(
            f"{str(r.get('id')):<8} {str(r.get('http', '-')):<6} "
            f"{str(r.get('old') or '-'):<10} {str(r.get('new')):<10} {r.get('url')}"
        )

    print(f"\nИзменено записей: {changed} из {len(catalog)}")

    if dry_run:
        print("[DRY-RUN] Файл не изменён.")
        return 0

    with CATALOG_PATH.open("w", encoding="utf-8") as f:
        json.dump(catalog, f, ensure_ascii=False, indent=2)
    print(f"[OK] Обновлён {CATALOG_PATH}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Проверка ссылок каталога Новосибирска")
    parser.add_argument("--dry-run", action="store_true", help="Не записывать изменения")
    args = parser.parse_args()
    return process(dry_run=args.dry_run)


if __name__ == "__main__":
    sys.exit(main())