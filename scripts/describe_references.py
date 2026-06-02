"""
describe_references.py — описывает реальные фото листов набора через GPT-4o.

Читает фото из data/references/real-photos/
Отправляет каждое в GPT-4o
Сохраняет описания в knowledge/product/reference-descriptions.md
                    и data/manifests/references_manifest.json

Запуск:
    python scripts/describe_references.py
"""

import os, sys, json, base64
from pathlib import Path
from datetime import datetime

try:
    from openai import OpenAI
except ImportError:
    print("pip install openai")
    sys.exit(1)

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

BASE        = Path(__file__).resolve().parent.parent
PHOTOS_DIR  = BASE / "data/references/real-photos"
OUT_MD      = BASE / "knowledge/product/reference-descriptions.md"
OUT_JSON    = BASE / "data/manifests/references_manifest.json"
PROCESSED   = BASE / "data/references/.described"
IMAGE_EXTS  = {".jpg", ".jpeg", ".png", ".webp"}

# ── 8 миров — подсказка для GPT ──────────────────────────────────────────────
WORLDS_HINT = """
В наборе Румбокс ровно 8 миров:
1. Грибной мир — банка с грибными домиками, котики
2. Пираты — корабль, флаг, сундук
3. Космос — НЛО, космонавт, ракета
4. Подводный мир — замок, кит, медузы
5. Цирк — шатёр, чемодан, клоун
6. Аэропорт — терминал, самолёт, чемоданы
7. Субмарина — жёлтая подлодка, бар, иллюминаторы
8. Кофейный остров — киоск, маяк, пальмы
"""

SYSTEM = """Ты эксперт по анализу наклеек и иллюстраций для детских товаров.
Твоя задача — точно описать что изображено на листе наклеек из набора Румбокс.
Описывай ТОЛЬКО то что реально видишь. Не придумывай. Язык: русский."""

def encode(path: Path) -> tuple[str, str]:
    ext = path.suffix.lower().lstrip(".")
    if ext == "jpg": ext = "jpeg"
    return base64.standard_b64encode(path.read_bytes()).decode(), ext

def load_processed() -> set:
    if PROCESSED.exists():
        return set(PROCESSED.read_text(encoding="utf-8").splitlines())
    return set()

def mark_processed(name: str):
    with open(PROCESSED, "a", encoding="utf-8") as f:
        f.write(name + "\n")

def describe_photo(path: Path, client: OpenAI, world_hint: str = "") -> str:
    b64, ext = encode(path)

    prompt = f"""Опиши этот лист наклеек из набора Румбокс.
{WORLDS_HINT}
{f'Предположительно это: {world_hint}' if world_hint else ''}

Структура ответа:

## {path.stem}

### Мир
[Название мира из списка выше, или "неизвестно"]

### Главные объекты (перечисли всё что видишь)
- [объект 1]: [описание — цвет, размер, стиль]
- [объект 2]: ...

### Персонажи / герои
- [персонаж]: [описание — вид, цвет, поза, выражение]

### Фоновые элементы
[что на фоне листа]

### Цветовая палитра
Основные цвета: [перечисли 4-5 цветов]
Тон: [тёплый / холодный / нейтральный]

### Стиль
[kawaii / мультяшный / реалистичный / другое]

### Ключевые элементы для промта генерации
[3-5 конкретных элементов которые ОБЯЗАТЕЛЬНО должны быть в сгенерированной карточке,
чтобы покупатель узнал этот мир]

### Что НЕ показывать (чего нет на листе)
[элементы которые могла бы придумать модель, но которых нет в реальном наборе]"""

    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": [
                {"type": "text", "text": prompt},
                {"type": "image_url", "image_url": {
                    "url": f"data:image/{ext};base64,{b64}",
                    "detail": "high"
                }},
            ]},
        ],
        max_tokens=1000,
    )
    return response.choices[0].message.content


def main():
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("\nОшибка: OPENAI_API_KEY не найден в .env")
        sys.exit(1)

    client = OpenAI(api_key=api_key)

    if not PHOTOS_DIR.exists():
        print(f"Папка не найдена: {PHOTOS_DIR}")
        print("Положи фото реальных листов набора в:")
        print(f"  {PHOTOS_DIR}")
        sys.exit(1)

    photos = sorted([
        f for f in PHOTOS_DIR.iterdir()
        if f.is_file() and f.suffix.lower() in IMAGE_EXTS
    ])

    if not photos:
        print(f"Фото не найдены в {PHOTOS_DIR}")
        sys.exit(1)

    processed = load_processed()
    to_process = [p for p in photos if p.name not in processed]

    print(f"\n{'='*56}")
    print(f"  Describe References — GPT-4o")
    print(f"{'='*56}")
    print(f"  Папка:  {PHOTOS_DIR}")
    print(f"  Всего фото: {len(photos)}")
    print(f"  Уже описано: {len(processed)}")
    print(f"  К обработке: {len(to_process)}")
    print(f"{'='*56}\n")

    if not to_process:
        print("Все фото уже описаны.")
        print(f"Результат: {OUT_MD}")
        return

    # Создаём/дополняем MD файл
    OUT_MD.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)

    if not OUT_MD.exists():
        OUT_MD.write_text(
            f"# Описания референсов — реальные листы набора\n\n"
            f"Создан: {datetime.now().strftime('%Y-%m-%d')}\n"
            f"Источник: {PHOTOS_DIR}\n\n"
            f"**Назначение:** Агенты читают этот файл перед написанием промта.\n"
            f"Каждое описание содержит точный список объектов с реального листа.\n"
            f"Промт генерации должен опираться на эти описания — не придумывать.\n\n"
            f"---\n\n",
            encoding="utf-8"
        )

    manifest = []
    if OUT_JSON.exists():
        try:
            manifest = json.loads(OUT_JSON.read_text(encoding="utf-8"))
        except:
            manifest = []

    for photo in to_process:
        print(f"[{datetime.now().strftime('%H:%M:%S')}] {photo.name}")
        print(f"  Отправляю в GPT-4o...")

        try:
            description = describe_photo(photo, client)

            # Добавляем в MD
            with open(OUT_MD, "a", encoding="utf-8") as f:
                f.write(description)
                f.write("\n\n---\n\n")

            # Добавляем в манифест
            manifest.append({
                "filename": photo.name,
                "path": str(photo),
                "described": datetime.now().strftime("%Y-%m-%d %H:%M"),
                "size_kb": round(photo.stat().st_size / 1024),
            })

            OUT_JSON.write_text(
                json.dumps(manifest, ensure_ascii=False, indent=2),
                encoding="utf-8"
            )

            mark_processed(photo.name)
            print(f"  ✓ Готово!")

        except Exception as e:
            print(f"  ✗ Ошибка: {e}")

    print(f"\n{'='*56}")
    print(f"  Готово! Описания сохранены:")
    print(f"  {OUT_MD}")
    print(f"\n  Теперь в Claude Code:")
    print(f"  Читай knowledge/product/reference-descriptions.md")
    print(f"  и запусти wb-card-prompt-writer")
    print(f"{'='*56}\n")


if __name__ == "__main__":
    main()
