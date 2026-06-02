"""
index_sources.py — индексирует исходники набора 8_1 без копирования.

Читает папку с исходниками, группирует файлы по типу,
создаёт карту для агентов.

Запуск:
    python scripts/index_sources.py
"""

import os, json
from pathlib import Path
from datetime import datetime

BASE       = Path(__file__).resolve().parent.parent
SOURCE_DIR = Path(r"D:\Документы\Перенос_из_C_2026-05-10\Топотыжки\Исходники 8_1")
OUT_MD     = BASE / "knowledge/product/source-files-index.md"
OUT_JSON   = BASE / "data/manifests/source_files_manifest.json"
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".psd", ".ai", ".tiff", ".tif"}

# Ключевые слова для автоматической классификации
CATEGORIES = {
    "образец":    ["образец", "sample", "master", "эталон", "мастер", "все"],
    "основа":     ["основа", "base", "фон", "background", "чистая", "empty"],
    "наклейки":   ["наклейк", "sticker", "герои", "предмет", "персонаж"],
    "пираты":     ["пират", "pirat", "3803", "3804"],
    "космос":     ["космос", "space", "3805", "3821", "3822"],
    "подводный":  ["подвод", "underwater", "джем", "3806", "3807", "подв_лод"],
    "цирк":       ["цирк", "circus", "3808", "3809", "цирк_дет"],
    "аэропорт":   ["аэропорт", "airport", "3810", "3811"],
    "субмарина":  ["субмарин", "submarine", "3812", "3813", "3821"],
    "кофейный":   ["кофе", "coffee", "остров", "3814", "3815"],
    "грибной":    ["гриб", "mushroom", "3816", "3817", "3818"],
    "промт":      ["промт", "prompt", "маст_промт", "мастер_промт"],
    "описание":   ["опис", "описан", "desc"],
    "инструкция": ["инструк", "instruc"],
}

def classify(filename: str) -> list:
    name = filename.lower()
    tags = []
    for cat, keywords in CATEGORIES.items():
        for kw in keywords:
            if kw in name:
                tags.append(cat)
                break
    return tags if tags else ["прочее"]

def index_sources(source_dir: Path) -> list:
    if not source_dir.exists():
        print(f"Папка не найдена: {source_dir}")
        return []

    all_files = sorted(source_dir.iterdir())
    entries   = []

    for f in all_files:
        if not f.is_file():
            continue
        ext     = f.suffix.lower()
        is_img  = ext in IMAGE_EXTS
        tags    = classify(f.name)
        stat    = f.stat()

        entries.append({
            "filename": f.name,
            "path":     str(f),
            "ext":      ext,
            "is_image": is_img,
            "size_kb":  round(stat.st_size / 1024),
            "modified": datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d"),
            "tags":     tags,
        })

    return entries

def save_outputs(entries: list, source_dir: Path):
    OUT_MD.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)

    # ── JSON манифест ──────────────────────────────────────────────────────
    manifest = {
        "created":    datetime.now().strftime("%Y-%m-%d %H:%M"),
        "source":     str(source_dir),
        "total":      len(entries),
        "images":     sum(1 for e in entries if e["is_image"]),
        "note":       "Файлы НЕ скопированы. Используй path для доступа.",
        "files":      entries,
    }
    OUT_JSON.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    # ── MD для агентов ─────────────────────────────────────────────────────
    images  = [e for e in entries if e["is_image"]]
    docs    = [e for e in entries if not e["is_image"]]

    # Группируем изображения по мирам
    worlds_order = [
        "пираты", "космос", "подводный", "цирк",
        "аэропорт", "субмарина", "кофейный", "грибной"
    ]
    grouped = {w: [] for w in worlds_order}
    grouped["образец"]    = []
    grouped["основа"]     = []
    grouped["наклейки"]   = []
    grouped["промт"]      = []
    grouped["описание"]   = []
    grouped["прочее"]     = []

    for e in images:
        placed = False
        for tag in e["tags"]:
            if tag in grouped:
                grouped[tag].append(e)
                placed = True
                break
        if not placed:
            grouped["прочее"].append(e)

    lines = [
        "# Индекс исходников набора 8_1",
        "",
        f"Источник: `{source_dir}`",
        f"Файлы НЕ скопированы — используй path для доступа.",
        f"Всего файлов: {len(entries)} | Изображений: {len(images)} | Документов: {len(docs)}",
        f"Обновлено: {datetime.now().strftime('%Y-%m-%d')}",
        "",
        "---",
        "",
        "## Структура комплекта (по словам автора)",
        "",
        "Каждый мир состоит из:",
        "- **Образец** — где все герои и предметы на своих местах (1 лист)",
        "- **Основа чистая** — фон без наклеек (1 лист)",
        "- **Наклейки** — герои и предметы (2 листа)",
        "",
        "Итого на 1 мир: 4 листа × 8 миров = **32 листа исходников**",
        "",
        "---",
        "",
        "## Файлы по мирам",
        "",
    ]

    label_map = {
        "образец":  "Образцы (эталоны)",
        "основа":   "Основы (чистые фоны)",
        "наклейки": "Листы наклеек",
        "промт":    "Промт-файлы",
        "описание": "Описания",
        "прочее":   "Прочие файлы",
    }

    world_labels = {
        "пираты":    "🏴‍☠️ Пираты",
        "космос":    "🚀 Космос",
        "подводный": "🐋 Подводный мир",
        "цирк":      "🎪 Цирк",
        "аэропорт":  "✈️ Аэропорт",
        "субмарина": "🟡 Субмарина",
        "кофейный":  "☕ Кофейный остров",
        "грибной":   "🍄 Грибной мир",
    }

    for world in worlds_order:
        files = grouped[world]
        wlbl  = world_labels.get(world, world.capitalize())
        lines.append(f"### {wlbl}")
        if files:
            lines.append("")
            lines.append("| Файл | Размер | Путь |")
            lines.append("|------|--------|------|")
            for e in files:
                lines.append(f"| {e['filename']} | {e['size_kb']} КБ | `{e['path']}` |")
        else:
            lines.append("_Файлы не распознаны автоматически — проверь вручную_")
        lines.append("")

    # Служебные группы
    for key in ["образец", "основа", "наклейки", "промт", "описание", "прочее"]:
        files = grouped[key]
        if not files:
            continue
        lbl = label_map.get(key, key.capitalize())
        lines.append(f"### {lbl}")
        lines.append("")
        lines.append("| Файл | Размер | Теги | Путь |")
        lines.append("|------|--------|------|------|")
        for e in files:
            tags = ", ".join(e["tags"])
            lines.append(f"| {e['filename']} | {e['size_kb']} КБ | {tags} | `{e['path']}` |")
        lines.append("")

    # Документы
    if docs:
        lines += [
            "---",
            "",
            "## Документы (не изображения)",
            "",
            "| Файл | Размер | Теги |",
            "|------|--------|------|",
        ]
        for e in docs:
            tags = ", ".join(e["tags"])
            lines.append(f"| {e['filename']} | {e['size_kb']} КБ | {tags} |")
        lines.append("")

    lines += [
        "---",
        "",
        "## Как использовать для describe_references.py",
        "",
        "Скопируй нужные образцы (по одному на мир) в:",
        f"`{BASE / 'data/references/real-photos/'}`",
        "",
        "Рекомендуемые файлы для копирования:",
        "- По одному **образцу** каждого мира (где все герои на местах)",
        "- Итого: 8 файлов",
        "",
        "Затем запусти:",
        "```",
        "python scripts/describe_references.py",
        "```",
    ]

    OUT_MD.write_text("\n".join(lines), encoding="utf-8")

def main():
    print(f"\n{'='*56}")
    print(f"  Index Sources — исходники набора 8_1")
    print(f"{'='*56}")
    print(f"  Источник: {SOURCE_DIR}")
    print()

    entries = index_sources(SOURCE_DIR)
    if not entries:
        return

    images = [e for e in entries if e["is_image"]]
    docs   = [e for e in entries if not e["is_image"]]

    print(f"  Найдено:")
    print(f"    Изображений: {len(images)}")
    print(f"    Документов:  {len(docs)}")
    print()

    # Показываем классификацию
    from collections import Counter
    all_tags = []
    for e in images:
        all_tags.extend(e["tags"])
    tag_counts = Counter(all_tags)

    print("  Автоклассификация:")
    for tag, cnt in sorted(tag_counts.items(), key=lambda x: -x[1]):
        print(f"    {tag:<15} {cnt} файлов")
    print()

    save_outputs(entries, SOURCE_DIR)

    print(f"  Сохранено:")
    print(f"    {OUT_MD}")
    print(f"    {OUT_JSON}")
    print()
    print(f"  Следующий шаг:")
    print(f"  Открой файл и проверь классификацию:")
    print(f"    notepad {OUT_MD}")
    print(f"  Затем скопируй образцы (8 файлов) в:")
    print(f"    {BASE / 'data/references/real-photos/'}")
    print(f"  И запусти:")
    print(f"    python scripts/describe_references.py")
    print(f"{'='*56}\n")

if __name__ == "__main__":
    main()
