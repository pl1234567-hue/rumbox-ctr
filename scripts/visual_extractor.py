"""
visual_extractor.py — zero-loss анализ исходников набора через GPT-4o.

Читает исходники из папки Исходники 8_1, группирует по мирам (образец + основа + наклейки),
отправляет в GPT-4o с мастер-промтом, сохраняет в knowledge/product/world-descriptions/

Запуск:
    python scripts/visual_extractor.py                    # все миры
    python scripts/visual_extractor.py --world пираты     # один мир
    python scripts/visual_extractor.py --world пираты --reset  # переобработать

Результат:
    knowledge/product/world-descriptions/pirates.md
    knowledge/product/world-descriptions/space.md
    ... (8 файлов)
"""

import os, sys, json, base64, argparse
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
SOURCE_DIR  = Path(r"D:\Документы\Перенос_из_C_2026-05-10\Топотыжки\Исходники 8_1")
OUT_DIR     = BASE / "knowledge/product/world-descriptions"
PROCESSED_F = BASE / "data/references/.extracted"
IMAGE_EXTS  = {".jpg", ".jpeg", ".png", ".webp", ".tiff", ".tif"}

# ── 8 миров — конфигурация ────────────────────────────────────────────────────

WORLDS = {
    "пираты": {
        "name_en": "pirates",
        "label":   "Пираты",
        "keywords": ["пират", "pirat", "3803", "3804"],
        "desc":    "Пиратский мир — корабль, флаг черепа, сундук, котик-пират, кит, акула",
    },
    "космос": {
        "name_en": "space",
        "label":   "Космос",
        "keywords": ["космос", "space", "3805", "3820", "3821"],
        "desc":    "Космический мир — НЛО, космонавт, ракета, планеты",
    },
    "подводный": {
        "name_en": "underwater",
        "label":   "Подводный мир",
        "keywords": ["подвод", "underwater", "джем", "3806", "3807"],
        "desc":    "Подводный мир — замок, кит, медузы, кораллы, рыбки",
    },
    "цирк": {
        "name_en": "circus",
        "label":   "Цирк",
        "keywords": ["цирк", "circus", "3808", "3809"],
        "desc":    "Цирковой мир — шатёр, чемодан, клоун, акробаты",
    },
    "аэропорт": {
        "name_en": "airport",
        "label":   "Аэропорт",
        "keywords": ["аэропорт", "airport", "3810", "3811"],
        "desc":    "Аэропорт — терминал, самолёт, чемоданы, стойки регистрации",
    },
    "субмарина": {
        "name_en": "submarine",
        "label":   "Субмарина",
        "keywords": ["субмарин", "submarine", "3812", "3813"],
        "desc":    "Субмарина — жёлтая подлодка, бар, иллюминаторы, море",
    },
    "кофейный": {
        "name_en": "coffee-island",
        "label":   "Кофейный остров",
        "keywords": ["кофе", "coffee", "остров", "3814", "3815"],
        "desc":    "Кофейный остров — киоск, маяк, пальмы, столики",
    },
    "грибной": {
        "name_en": "mushroom",
        "label":   "Грибной мир",
        "keywords": ["гриб", "mushroom", "3816", "3817", "3818"],
        "desc":    "Грибной мир — банка-терраривум, грибные домики, котики, радуга",
    },
}

TYPE_KEYWORDS = {
    "образец":  ["образец", "sample", "мастер_вид", "мастер вид", "assembled", "5110", "5111"],
    "основа":   ["основа", "base", "фон", "background", "чистая", "empty"],
    "наклейки": ["наклейк", "sticker", "герои", "предмет", "5113"],
}

# ── System prompt (блок 1) ────────────────────────────────────────────────────

SYSTEM_PROMPT = """You are a forensic visual analyst, prompt engineer and scene archivist.

Your task: perform COMPLETE zero-loss visual extraction from rumbox sticker set references,
then produce a bilingual master database for AI image and video generation.

Zero-loss extraction rules — non-negotiable:
- Never skip any visible element, no matter how small
- Never merge different elements into one entry
- Never replace enumeration with generalizations like "various decorations"
- Never ignore small details, paired elements, structural parts, background objects,
  partially visible objects
- Never invent details not visible in references
- Never change character appearance relative to reference
- Never change art style to realistic, 3D, clay, plush, vinyl, anime-render

If there is a choice between brevity and completeness — always choose completeness.
A response cannot be finalized until self-audit passes completely.

Language: respond in Russian for all RU fields, English for all EN fields."""

# ── User prompt (блок 2) ─────────────────────────────────────────────────────

def build_user_prompt(world_key: str, files: dict) -> str:
    w = WORLDS[world_key]

    ref_lines = []
    for ftype, path in files.items():
        if path:
            ref_lines.append(f"- {ftype}: {Path(path).name}")

    refs_text = "\n".join(ref_lines) if ref_lines else "- см. прикреплённые изображения"

    return f"""## ЗАДАНИЕ: Zero-Loss Analysis — набор «{w['label']}»

### Референсы (прикреплены к этому сообщению):
{refs_text}

### Описание набора: {w['desc']}
### Целевые модели: GPT Image / Nano Banana / Kling

---

Выполни анализ строго по протоколу:

**Шаг 1.** Список ВСЕГО что видишь на assembled example (образец со всеми элементами).
**Шаг 2.** Список ВСЕГО что видишь на base sheet (чистая основа без наклеек).
**Шаг 3.** Список ВСЕГО что видишь на каждом sticker sheet (листы наклеек).
  Не смешивай источники на этом шаге.
**Шаг 4.** Сведи в единую inventory table.
**Шаг 5–7.** Сверка + проверка полноты.
**Шаг 8.** Формируй итоговые prompts.

---

## ФОРМАТ ВЫВОДА

### 1. КЛАССИФИКАЦИЯ РЕФЕРЕНСОВ
Ref A: [что это] | Уверенность: [высокая/средняя/низкая]
[для каждого референса]

---

### 2. ЖУРНАЛ ИЗВЛЕЧЕНИЯ

#### 2.1 Assembled Example — все видимые элементы
[Пронумерованный список без пропусков. Нельзя писать "и другие мелкие детали".]

#### 2.2 Base Sheet — все видимые элементы
[Пронумерованный список: фон, геометрия сцены, встроенные декоративные элементы]

#### 2.3 Sticker Sheet(s) — все видимые элементы
[Для каждого листа отдельно, пронумерованный список каждого элемента]

---

### 3. СВЕРКА
3.1 На sticker sheets и использованы в assembled: [список]
3.2 На sticker sheets, НЕ использованы в assembled: [список]
3.3 В assembled, нечёткие на листах: [список]
3.4 Только на base sheet: [список]

---

### 4. ПОЛНАЯ ТАБЛИЦА ЭЛЕМЕНТОВ

Для КАЖДОГО элемента отдельная запись (пример формата):

---
ID: {w['name_en'].upper()}-001
Категория: персонаж
Источник: assembled + sticker-1
Количество: 1
Использован в assembled: да
RU описание: Белый котик-пират в тёмно-синей треуголке с черепом
EN description: White cat pirate wearing dark blue tricorn hat with skull
RU для генерации: белый пушистый кот-пират kawaii с тёмно-синей треуголкой, жёлтой пряжкой, взгляд влево
EN for generation: white fluffy kawaii cat pirate with dark blue tricorn hat, gold buckle, looking left
Форма: округлое chibi-тело, большие круглые глаза
Цвета: белый мех, тёмно-синяя шляпа #1A2B5A, розовые уши, чёрный контур
Контур и тени: чёрный clean outline 2-3px, мягкий cel-shading
Поза: сидит/стоит, анфас с лёгким поворотом влево
Выражение: весёлое, полуоткрытый рот
Одежда/аксессуары: треуголка с черепом, возможно пояс или повязка
Относительный размер: крупный (основной персонаж сцены)
Ключевые идентификаторы: белый мех, треуголка с черепом, chibi-пропорции
Заметки для видео: может махать лапой, моргать, наклонять голову
Неопределённость: нет
---

[Повторить для каждого элемента]

---

### 5. СТИЛЕВОЕ ДНК
RU: [полное описание: линия контура, тени, насыщенность, пропорции, детализация]
EN: [full style description]

---

### 6. ОПИСАНИЕ ЛИСТА-ОСНОВЫ (BASE SHEET)
RU: [формат, фон, цвета, геометрия сцены, перспектива, пустые зоны для наклеек]
EN: [format, background, colors, scene geometry, perspective, empty zones]

---

### 7. КАРТА СОБРАННОЙ СЦЕНЫ
RU: [сверху-вниз, слева-направо, передний/средний/задний план, центр композиции]
EN: [top-to-bottom, left-to-right description]

---

### 8. БИБЛИЯ ПЕРСОНАЖЕЙ
Для каждого персонажа:
**Имя/ID:** | **RU:** | **EN:** | **Identity anchors:** | **Forbidden deviations:** | **Video motion:**

---

### 9. БИБЛИЯ ПРЕДМЕТОВ
Для каждого предмета:
**ID:** | **RU:** | **EN:** | **Identity anchors:** | **Forbidden:** | **Animation notes:**

---

### 10. БИБЛИЯ СРЕДЫ
RU: | EN:

---

### 11. МАСТЕР-ПРОМТ ДЛЯ ИЗОБРАЖЕНИЯ
RU: [полный промт — без белой окантовки, без вида физической наклейки]
EN: [no sticker border, no sticker sheet, no plastic film, no die-cut edge,
no watermark, no text, no product-photo look, no realistic, no 3D]

---

### 12. МАСТЕР-ПРОМТ ДЛЯ ВИДЕО (Kling/Runway)
RU: | EN:

---

### 13. НЕГАТИВНЫЙ ПРОМТ
RU: | EN:
Обязательно: white sticker border, sticker sheet background, plastic film,
die-cut edge, lamination glare, watermark, text overlay, product photo,
realistic style, 3D render, clay, plush toy, vinyl toy

---

### 14. ТЕСТОВЫЙ ПРОМТ DALL-E / GPT IMAGE
RU: | EN:

---

### 15. САМОПРОВЕРКА ПОЛНОТЫ
Ответь ДА/НЕТ + комментарий если НЕТ:
[ ] Все персонажи перечислены отдельно?
[ ] Все животные и существа перечислены отдельно?
[ ] Все мелкие предметы перечислены?
[ ] Все структурные детали сцены перечислены?
[ ] Все декоративные элементы перечислены?
[ ] Base sheet описан полностью с геометрией?
[ ] Все элементы sticker sheets учтены?
[ ] Неиспользованные элементы помечены?
[ ] Вид физической наклейки исключён из генерационных промтов?
[ ] Все неопределённости зафиксированы?

Если хотя бы один ответ НЕТ — продолжи анализ, не завершай ответ.

---

### 16. НЕОПРЕДЕЛЁННЫЕ МЕСТА
RU: | EN:"""

# ── Утилиты ───────────────────────────────────────────────────────────────────

def encode_image(path: Path) -> tuple:
    ext = path.suffix.lower().lstrip(".")
    if ext in ("jpg",): ext = "jpeg"
    if ext in ("tiff", "tif"): ext = "jpeg"
    data = base64.standard_b64encode(path.read_bytes()).decode()
    return data, ext

def load_processed() -> set:
    if PROCESSED_F.exists():
        return set(PROCESSED_F.read_text(encoding="utf-8").splitlines())
    return set()

def mark_processed(world_key: str):
    PROCESSED_F.parent.mkdir(parents=True, exist_ok=True)
    with open(PROCESSED_F, "a", encoding="utf-8") as f:
        f.write(world_key + "\n")

def detect_world(filename: str) -> str | None:
    name = filename.lower()
    for world_key, data in WORLDS.items():
        for kw in data["keywords"]:
            if kw in name:
                return world_key
    return None

def detect_type(filename: str) -> str:
    name = filename.lower()
    for ftype, keywords in TYPE_KEYWORDS.items():
        for kw in keywords:
            if kw in name:
                return ftype
    return "наклейки"

def scan_source_dir(source_dir: Path) -> dict:
    """Группирует файлы по мирам. Возвращает {world_key: {тип: [файлы]}}"""
    groups = {w: {"образец": [], "основа": [], "наклейки": []} for w in WORLDS}
    unknown = []

    if not source_dir.exists():
        return groups, unknown

    for f in sorted(source_dir.iterdir()):
        if not f.is_file() or f.suffix.lower() not in IMAGE_EXTS:
            continue
        world = detect_world(f.name)
        ftype = detect_type(f.name)
        if world:
            groups[world][ftype].append(f)
        else:
            unknown.append(f)

    return groups, unknown

def call_gpt4o(client: OpenAI, world_key: str,
               files_by_type: dict) -> str:
    """Отправляет все файлы мира в GPT-4o с мастер-промтом."""

    # Собираем все изображения
    image_content = []
    files_info = {}

    for ftype in ["образец", "основа", "наклейки"]:
        files = files_by_type.get(ftype, [])
        for f in files:
            try:
                b64, ext = encode_image(f)
                image_content.append({
                    "type": "image_url",
                    "image_url": {
                        "url": f"data:image/{ext};base64,{b64}",
                        "detail": "high"
                    }
                })
                files_info[ftype] = str(f)
                print(f"    + {ftype}: {f.name} ({f.stat().st_size // 1024} КБ)")
            except Exception as e:
                print(f"    ! Ошибка загрузки {f.name}: {e}")

    if not image_content:
        return "Ошибка: нет файлов для анализа"

    user_text = build_user_prompt(world_key, files_info)

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": [
            {"type": "text", "text": user_text},
            *image_content
        ]}
    ]

    response = client.chat.completions.create(
        model="gpt-4o",
        messages=messages,
        max_tokens=4096,
    )
    return response.choices[0].message.content

# ── Основная логика ───────────────────────────────────────────────────────────

def process_world(world_key: str, files_by_type: dict, client: OpenAI):
    w = WORLDS[world_key]
    out_file = OUT_DIR / f"{w['name_en']}.md"

    total_files = sum(len(v) for v in files_by_type.values())
    if total_files == 0:
        print(f"  ⚠  Нет файлов для мира «{w['label']}» — пропускаю")
        return False

    print(f"\n  Мир: {w['label']}")
    print(f"  Файлов: образец={len(files_by_type['образец'])}, "
          f"основа={len(files_by_type['основа'])}, "
          f"наклейки={len(files_by_type['наклейки'])}")

    if len(files_by_type["образец"]) == 0:
        print(f"  ⚠  Нет образца (assembled example) — результат будет неполным")

    try:
        print(f"  Отправляю в GPT-4o...")
        result = call_gpt4o(client, world_key, files_by_type)

        OUT_DIR.mkdir(parents=True, exist_ok=True)
        header = (
            f"# {w['label']} — Zero-Loss Description\n\n"
            f"Набор: {w['desc']}\n"
            f"Создан: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n"
            f"Источник: {SOURCE_DIR}\n\n"
            f"**Использование:** wb-card-prompt-writer читает этот файл\n"
            f"и использует ТОЛЬКО объекты из COMPLETE INVENTORY TABLE.\n\n"
            f"---\n\n"
        )
        out_file.write_text(header + result, encoding="utf-8")
        mark_processed(world_key)
        print(f"  ✓ Сохранено: {out_file.name}")
        return True

    except Exception as e:
        print(f"  ✗ Ошибка: {e}")
        return False

def main():
    parser = argparse.ArgumentParser(
        description="Zero-loss visual extraction для исходников Румбокс"
    )
    parser.add_argument("--world",  default=None,
        help="Обработать один мир: пираты, космос, подводный, цирк, аэропорт, субмарина, кофейный, грибной")
    parser.add_argument("--reset", action="store_true",
        help="Сбросить список обработанных миров")
    parser.add_argument("--list",  action="store_true",
        help="Показать найденные файлы без обработки")
    args = parser.parse_args()

    # Сброс
    if args.reset and PROCESSED_F.exists():
        PROCESSED_F.unlink()
        print("Список обработанных сброшен.")

    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key and not args.list:
        print("\nОшибка: OPENAI_API_KEY не найден в .env")
        sys.exit(1)

    print(f"\n{'='*60}")
    print(f"  Visual Extractor — Румбокс 8 миров")
    print(f"  Источник: {SOURCE_DIR}")
    print(f"{'='*60}\n")

    # Сканируем папку
    groups, unknown = scan_source_dir(SOURCE_DIR)

    # Показываем что нашли
    print("  Найдено файлов по мирам:")
    for world_key, files_by_type in groups.items():
        total = sum(len(v) for v in files_by_type.values())
        status = "✓" if total > 0 else "✗"
        label = WORLDS[world_key]["label"]
        details = f"образец:{len(files_by_type['образец'])} основа:{len(files_by_type['основа'])} наклейки:{len(files_by_type['наклейки'])}"
        print(f"  {status}  {label:<20} {details}")

    if unknown:
        print(f"\n  Нераспознанных файлов: {len(unknown)}")
        for f in unknown[:5]:
            print(f"    - {f.name}")
        if len(unknown) > 5:
            print(f"    ... и ещё {len(unknown)-5}")

    if args.list:
        return

    processed = load_processed()
    client    = OpenAI(api_key=api_key)

    # Определяем что обрабатывать
    if args.world:
        worlds_to_process = [args.world.lower()]
        if worlds_to_process[0] not in WORLDS:
            print(f"\nНеизвестный мир: {args.world}")
            print(f"Доступные: {', '.join(WORLDS.keys())}")
            sys.exit(1)
    else:
        worlds_to_process = list(WORLDS.keys())

    done = 0
    for world_key in worlds_to_process:
        if world_key in processed and not args.reset:
            w = WORLDS[world_key]
            print(f"\n  ⏭  {w['label']} — уже обработан")
            continue

        success = process_world(world_key, groups[world_key], client)
        if success:
            done += 1

    print(f"\n{'='*60}")
    print(f"  Обработано: {done} миров")
    print(f"  Результаты: {OUT_DIR}")
    print(f"\n  В Claude Code:")
    print(f"  Запусти wb-card-prompt-writer.")
    print(f"  Читай knowledge/product/world-descriptions/")
    print(f"  Используй ТОЛЬКО объекты из COMPLETE INVENTORY TABLE")
    print(f"{'='*60}\n")

if __name__ == "__main__":
    main()
