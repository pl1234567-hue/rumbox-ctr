"""
image_watcher.py — автоматический описыватель карточек WB через GPT-4o.

Следит за папкой data/images/main-photo-tests/
Как только появляется новый PNG/JPG — отправляет в GPT-4o и сохраняет MD.

Запуск:
    python scripts/image_watcher.py

Настройка ключа (один раз):
    Создай файл .env в корне проекта:
        OPENAI_API_KEY=sk-...
"""

import os
import sys
import time
import base64
import hashlib
from pathlib import Path
from datetime import datetime

# ── Зависимости ───────────────────────────────────────────────────────────────
try:
    from openai import OpenAI
except ImportError:
    print("Установи openai: pip install openai")
    sys.exit(1)

try:
    from watchdog.observers import Observer
    from watchdog.events import FileSystemEventHandler
except ImportError:
    print("Установи watchdog: pip install watchdog")
    sys.exit(1)

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # .env не обязателен, ключ можно задать через переменную окружения

# ── Конфиг ────────────────────────────────────────────────────────────────────

BASE       = Path(__file__).resolve().parent.parent
WATCH_DIR  = BASE / "data" / "images" / "main-photo-tests"
OUTPUT_DIR = BASE / "outputs" / "image-descriptions"
PROCESSED  = BASE / "data" / "images" / ".processed"   # файл со списком обработанных

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp"}
MODEL      = "gpt-4o"
POLL_SEC   = 2   # интервал проверки папки (секунды)

# ── Промт для GPT-4o ──────────────────────────────────────────────────────────

SYSTEM_PROMPT = """Ты эксперт по анализу карточек товаров на маркетплейсе Wildberries.
Твоя задача — точно описать визуальное содержимое карточки в структурированном формате.
Описывай только то что видишь. Не додумывай. Язык ответа — русский."""

def build_user_prompt(filename: str) -> str:
    # Определяем вариант из имени файла (A, B, C...)
    name = Path(filename).stem.upper()
    variant = ""
    for letter in ["_A_", "_B_", "_C_", "_D_"]:
        if letter in name:
            variant = letter.strip("_")
            break

    variant_label = f"Вариант {variant}" if variant else "Карточка"

    return f"""Опиши эту карточку товара WB ({variant_label}, файл: {filename}).

Строго следуй этой структуре:

## {variant_label} — {filename}

### Визуальная композиция
- **Фон:** [цвет, текстура]
- **Главный объект:** [что в центре, размер]
- **Расположение элементов:** [верх/центр/низ — что где]
- **Цветовая палитра:** [3-4 цвета, тон]

### Текст на карточке
- **Заголовок:** "[точный текст]"
- **Подзаголовок:** "[точный текст или "нет"]"
- **Бейджи/плашки:** "[текст или "нет"]"
- **Читаемость в миниатюре 100px:** хорошая / средняя / плохая

### Товар и содержимое
- **Что показано:** [описание]
- **8 миров:** [видны все 8 / частично N / не видны / другое]
- **Количество элементов:** много / умеренно / минимум
- **Дополнительные объекты:** [руки, пинцет, упаковка — что есть]

### ЦА и эмоция
- **Кому адресована:** [мама девочки / мальчика / подарок / антистресс / универсально]
- **Эмоциональный тон:** [весёлый / уютный / деловой / нейтральный]
- **Главный триггер:** [что должно зацепить покупателя]

### Технические параметры
- **Формат:** [3:4 / квадрат / другое]
- **Стиль:** [kawaii / реалистичный / инфографика / иллюстрация]
- **Проблемы:** [перегруз / нечитаемость / пустота / нет — если нет проблем]

### CTR-оценка
- **Потенциал CTR:** [1-10]
- **Главная сильная сторона:** [одна фраза]
- **Главная слабость:** [одна фраза]"""


# ── Обработка одного изображения ─────────────────────────────────────────────

def encode_image(path: Path) -> str:
    with open(path, "rb") as f:
        return base64.standard_b64encode(f.read()).decode("utf-8")

def file_hash(path: Path) -> str:
    return hashlib.md5(path.read_bytes()).hexdigest()[:8]

def load_processed() -> set:
    if PROCESSED.exists():
        return set(PROCESSED.read_text(encoding="utf-8").splitlines())
    return set()

def mark_processed(filename: str):
    with open(PROCESSED, "a", encoding="utf-8") as f:
        f.write(filename + "\n")

def describe_image(path: Path, client: OpenAI) -> str:
    ext = path.suffix.lower().lstrip(".")
    if ext == "jpg": ext = "jpeg"

    img_b64   = encode_image(path)
    user_text = build_user_prompt(path.name)

    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": [
                    {"type": "text",      "text": user_text},
                    {"type": "image_url", "image_url": {
                        "url": f"data:image/{ext};base64,{img_b64}",
                        "detail": "high"
                    }},
                ],
            },
        ],
        max_tokens=1500,
    )
    return response.choices[0].message.content

def save_description(path: Path, description: str):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Группируем по SKU если есть в имени файла
    stem  = path.stem  # WB_402306226_A_2026-05-31
    parts = stem.split("_")
    sku   = next((p for p in parts if p.isdigit() and len(p) > 6), "unknown")
    date  = datetime.now().strftime("%Y-%m-%d")

    # Находим или создаём общий файл для этого SKU
    out_file = OUTPUT_DIR / f"{date}-{sku}-variants.md"

    header = ""
    if not out_file.exists():
        header = f"# Описание вариантов карточки — SKU {sku}\nДата: {date}\n\n---\n\n"

    with open(out_file, "a", encoding="utf-8") as f:
        f.write(header)
        f.write(description)
        f.write("\n\n---\n\n")

    print(f"  → Сохранено: {out_file.name}")
    return out_file

def process_image(path: Path, client: OpenAI, processed: set):
    if path.name in processed:
        return

    print(f"\n[{datetime.now().strftime('%H:%M:%S')}] Новый файл: {path.name}")
    print(f"  Отправляю в GPT-4o...")

    try:
        description = describe_image(path, client)
        out_file    = save_description(path, description)
        mark_processed(path.name)
        processed.add(path.name)

        print(f"  ✓ Готово!")
        print(f"\n  Для Claude Code:")
        print(f"  Читай outputs/image-descriptions/{out_file.name}")
        print(f"  и запусти wb-ab-test-analyst")

    except Exception as e:
        print(f"  ✗ Ошибка: {e}")

# ── Режим вотчера (следит за папкой) ─────────────────────────────────────────

class ImageHandler(FileSystemEventHandler):
    def __init__(self, client: OpenAI, processed: set):
        self.client    = client
        self.processed = processed

    def on_created(self, event):
        if event.is_directory:
            return
        path = Path(event.src_path)
        if path.suffix.lower() in IMAGE_EXTS:
            time.sleep(0.5)  # ждём пока файл допишется
            process_image(path, self.client, self.processed)

    def on_moved(self, event):
        # Срабатывает когда файл копируют в папку
        if not event.is_directory:
            path = Path(event.dest_path)
            if path.suffix.lower() in IMAGE_EXTS:
                time.sleep(0.5)
                process_image(path, self.client, self.processed)

# ── Режим разовой обработки папки ────────────────────────────────────────────

def process_existing(client: OpenAI, processed: set):
    images = [f for f in WATCH_DIR.iterdir()
              if f.is_file() and f.suffix.lower() in IMAGE_EXTS
              and f.name not in processed]

    if not images:
        print("  Новых изображений нет.")
        return

    print(f"  Найдено необработанных: {len(images)}")
    for img in sorted(images):
        process_image(img, client, processed)

# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    # Ключ API
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("\nОшибка: OPENAI_API_KEY не найден.")
        print("Добавь в файл .env в корне проекта:")
        print("  OPENAI_API_KEY=sk-...")
        print("\nИли задай переменную окружения:")
        print("  $env:OPENAI_API_KEY='sk-...'")
        sys.exit(1)

    client = OpenAI(api_key=api_key)

    # Создаём папки
    WATCH_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    processed = load_processed()

    print(f"\n{'='*56}")
    print(f"  WB Image Watcher — GPT-4o автоописание карточек")
    print(f"{'='*56}")
    print(f"  Папка:  {WATCH_DIR}")
    print(f"  Выход:  {OUTPUT_DIR}")
    print(f"  Модель: {MODEL}")
    print(f"  Уже обработано: {len(processed)} файлов")
    print(f"{'='*56}\n")

    # Сначала обрабатываем то что уже есть в папке
    print("Проверяю существующие файлы...")
    process_existing(client, processed)

    # Запускаем вотчер
    print(f"\nСлежу за папкой... (Ctrl+C для остановки)")
    print(f"Кидай PNG/JPG в:")
    print(f"  {WATCH_DIR}\n")

    handler  = ImageHandler(client, processed)
    observer = Observer()
    observer.schedule(handler, str(WATCH_DIR), recursive=False)
    observer.start()

    try:
        while True:
            time.sleep(POLL_SEC)
    except KeyboardInterrupt:
        observer.stop()
        print("\nОстановлено.")

    observer.join()

if __name__ == "__main__":
    main()
