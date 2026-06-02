"""
index_review_photos.py — индексирует фото отзывов без копирования.

Создаёт два файла:
1. data/manifests/review_photos_manifest.json — пути + метаданные
2. knowledge/product/review-photos-index.md  — описание для агентов

Фото НЕ копируются. Агенты читают индекс и обращаются к оригиналам по пути.

Запуск из корня проекта:
    python scripts/index_review_photos.py --source "D:\Документы\Перенос_из_С_2026-05-10\Топотыжки\Набор 8_8\Карточка\Фото отзывов"
"""

import os
import json
import argparse
from pathlib import Path
from datetime import datetime

BASE       = Path(__file__).resolve().parent.parent
MANIFEST   = BASE / "data/manifests/review_photos_manifest.json"
INDEX_MD   = BASE / "knowledge/product/review-photos-index.md"
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp"}


def index_photos(source_dir: Path) -> list:
    if not source_dir.exists():
        print(f"Папка не найдена: {source_dir}")
        return []

    photos = sorted([
        f for f in source_dir.iterdir()
        if f.is_file() and f.suffix.lower() in IMAGE_EXTS
    ])

    print(f"Найдено фото: {len(photos)}")

    entries = []
    for i, photo in enumerate(photos, 1):
        stat = photo.stat()
        entries.append({
            "id": i,
            "filename": photo.name,
            "path": str(photo),           # абсолютный путь — не копируем
            "size_kb": round(stat.st_size / 1024),
            "modified": datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d"),
            "tags": [],                   # заполняется вручную или через GPT
            "description": "",            # заполняется после анализа
        })

    return entries


def save_manifest(entries: list):
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    manifest = {
        "created": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "total": len(entries),
        "source": str(Path(entries[0]["path"]).parent) if entries else "",
        "note": "Фото НЕ скопированы. Используй path для доступа к оригиналу.",
        "photos": entries,
    }
    with open(MANIFEST, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    print(f"Манифест: {MANIFEST}")


def save_index_md(entries: list, source_dir: Path):
    INDEX_MD.parent.mkdir(parents=True, exist_ok=True)

    lines = [
        "# Индекс фото из отзывов покупателей",
        "",
        f"Источник: `{source_dir}`",
        f"Фото НЕ скопированы — агент обращается к оригиналам по пути.",
        f"Всего фото: {len(entries)}",
        f"Обновлено: {datetime.now().strftime('%Y-%m-%d')}",
        "",
        "---",
        "",
        "## Как использовать",
        "",
        "Агент читает этот файл и манифест:",
        f"`data/manifests/review_photos_manifest.json`",
        "",
        "Для анализа конкретного фото — берёт `path` из манифеста.",
        "Для передачи в GPT-4o — `image_watcher.py` умеет читать по пути.",
        "",
        "---",
        "",
        "## Что видно на фото (заполнить после анализа)",
        "",
        "### Категории которые нужно найти",
        "- [ ] Руки с пинцетом — показывают процесс",
        "- [ ] Развороты листов — показывают содержимое",
        "- [ ] Готовые сцены — показывают результат",
        "- [ ] Дети за процессом — эмоция и ЦА",
        "- [ ] Упаковка/коробка — подарочный вид",
        "- [ ] Крупные планы наклеек — детализация",
        "",
        "### Лучшие фото для фотоворонки (заполнить вручную)",
        "| # | Файл | Что показывает | Слайд воронки |",
        "|---|------|----------------|---------------|",
        "| — | — | — | — |",
        "",
        "---",
        "",
        "## Список всех фото",
        "",
        "| # | Файл | Размер | Дата |",
        "|---|------|--------|------|",
    ]

    for e in entries:
        lines.append(f"| {e['id']} | {e['filename']} | {e['size_kb']} КБ | {e['modified']} |")

    lines += [
        "",
        "---",
        "",
        "## Путь к папке с оригиналами",
        f"```",
        str(source_dir),
        "```",
    ]

    INDEX_MD.write_text("\n".join(lines), encoding="utf-8")
    print(f"Индекс: {INDEX_MD}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--source",
        default=r"D:\Документы\Перенос_из_С_2026-05-10\Топотыжки\Набор 8_8\Карточка\Фото отзывов",
        help="Путь к папке с фото отзывов"
    )
    args = parser.parse_args()

    source_dir = Path(args.source)
    print(f"\nИндексирую: {source_dir}")

    entries = index_photos(source_dir)
    if not entries:
        return

    save_manifest(entries)
    save_index_md(entries, source_dir)

    print(f"\nГотово! Память не тронута.")
    print(f"Фото на месте: {source_dir}")
    print(f"\nДля анализа фото запусти в Claude Code:")
    print(f"  Читай knowledge/product/review-photos-index.md")
    print(f"  Выбери лучшие фото для фотоворонки из манифеста")


if __name__ == "__main__":
    main()
