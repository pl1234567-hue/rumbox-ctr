"""
preflight_check.py — умный валидатор данных перед запуском агента анализа ЦА.

Запуск:
    python scripts/preflight_check.py

Что делает:
    1. Проверяет наличие всех нужных файлов и папок
    2. Показывает дату последнего обновления каждого источника
    3. Предупреждает если данные устарели (> 30 дней)
    4. Если чего-то нет — показывает ТОЧНЫЙ путь куда положить файл
    5. После того как ты создал файлы — перезапусти, он проверит снова
    6. Когда всё готово — выдаёт промты для запуска агента по шагам
"""

import os
import sys
import json
from pathlib import Path
from datetime import datetime, timedelta

# ── Конфиг ───────────────────────────────────────────────────────────────────

# Автоопределение корня проекта (папка выше scripts/)
BASE = Path(__file__).resolve().parent.parent
STALE_DAYS = 30  # считать данные устаревшими если старше N дней

# Цвета для терминала Windows
class C:
    OK    = "\033[92m"   # зелёный
    WARN  = "\033[93m"   # жёлтый
    ERR   = "\033[91m"   # красный
    BOLD  = "\033[1m"
    DIM   = "\033[2m"
    RESET = "\033[0m"
    BLUE  = "\033[94m"
    CYAN  = "\033[96m"

def ok(msg):    print(f"  {C.OK}✓{C.RESET}  {msg}")
def warn(msg):  print(f"  {C.WARN}⚠{C.RESET}  {msg}")
def err(msg):   print(f"  {C.ERR}✗{C.RESET}  {msg}")
def info(msg):  print(f"  {C.BLUE}→{C.RESET}  {msg}")
def dim(msg):   print(f"     {C.DIM}{msg}{C.RESET}")

# ── Определения файлов ────────────────────────────────────────────────────────

REQUIRED = {
    "Списки артикулов WB": [
        {
            "path": "data/input/wb_lider.txt",
            "label": "Артикул/ссылка лидера WB",
            "instruction": "Открой WB, найди лидера в категории «румбокс».\nСкопируй артикул (число из URL) и вставь в файл — одна строка.",
            "example": "123456789",
            "critical": True,
        },
        {
            "path": "data/input/wb_competitors.txt",
            "label": "Артикулы конкурентов WB (топ-10)",
            "instruction": "Открой выдачу WB по запросу «румбокс наклейки».\nСкопируй артикулы топ-10 конкурентов — каждый на новой строке.",
            "example": "111111111\n222222222\n333333333",
            "critical": True,
        },
    ],
    "Списки артикулов Ozon": [
        {
            "path": "data/input/ozon_lider.txt",
            "label": "Артикул/ссылка лидера Ozon",
            "instruction": "Открой Ozon, найди лидера в категории.\nСкопируй ID товара из URL.",
            "example": "1234567890",
            "critical": False,
        },
        {
            "path": "data/input/ozon_competitors.txt",
            "label": "Артикулы конкурентов Ozon",
            "instruction": "Скопируй ID товаров топ-10 конкурентов на Ozon.",
            "example": "1111111111\n2222222222",
            "critical": False,
        },
    ],
    "Фото карточек": [
        {
            "path": "assets/WB_Lider",
            "label": "Фото карточки лидера WB",
            "is_dir": True,
            "min_files": 3,
            "ext": [".jpg", ".jpeg", ".png", ".webp"],
            "instruction": "Запусти скрипт загрузки:\n  python scripts/download_all_cards.py\n\nИли вручную: сохрани фото карточки лидера WB (главное + слайды).",
            "critical": True,
        },
        {
            "path": "assets/WB_new_konkurent",
            "label": "Фото карточек конкурентов WB",
            "is_dir": True,
            "min_files": 5,
            "ext": [".jpg", ".jpeg", ".png", ".webp"],
            "instruction": "Запусти: python scripts/download_all_cards.py\n\nИли сохрани вручную главные фото конкурентов WB.",
            "critical": True,
        },
        {
            "path": "assets/Ozon_Lider",
            "label": "Фото карточки лидера Ozon",
            "is_dir": True,
            "min_files": 1,
            "ext": [".jpg", ".jpeg", ".png", ".webp"],
            "instruction": "Запусти: python scripts/download_all_cards.py",
            "critical": False,
        },
        {
            "path": "assets/Ozon_new_konkurent",
            "label": "Фото карточек конкурентов Ozon",
            "is_dir": True,
            "min_files": 3,
            "ext": [".jpg", ".jpeg", ".png", ".webp"],
            "instruction": "Запусти: python scripts/download_all_cards.py",
            "critical": False,
        },
    ],
    "Метаданные (manifests)": [
        {
            "path": "data/manifests/wb_lider_manifest.json",
            "label": "Метаданные лидера WB (цена, рейтинг, кол-во отзывов)",
            "instruction": "Создаётся автоматически скриптом download_all_cards.py.\nЕсли нет — запусти: python scripts/download_all_cards.py",
            "critical": True,
        },
        {
            "path": "data/manifests/wb_competitors_manifest.json",
            "label": "Метаданные конкурентов WB",
            "instruction": "Создаётся скриптом download_all_cards.py.",
            "critical": False,
        },
    ],
    "Отзывы покупателей": [
        {
            "path": "data/reviews/wb_reviews.csv",
            "label": "Отзывы WB (CSV, только столбец с текстом)",
            "instruction": (
                "1. Открой MPStats / Moneyplace или ЛК WB\n"
                "2. Выгрузи отзывы своей карточки + лидера + топ-5 конкурентов\n"
                "3. Открой в Excel\n"
                "4. Удали ВСЕ столбцы кроме текста отзыва\n"
                "5. Сохрани как CSV (разделитель — запятая, кодировка UTF-8)\n"
                "6. Положи файл в папку ниже"
            ),
            "example": "text\n\"Отличный набор, дочка в восторге!\"\n\"750 наклеек — это много\"",
            "critical": True,
        },
        {
            "path": "data/reviews/ozon_reviews.csv",
            "label": "Отзывы Ozon (CSV, только столбец с текстом)",
            "instruction": "Аналогично WB — выгрузи отзывы с Ozon, оставь только текст.",
            "critical": False,
        },
    ],
}

# ── Вспомогательные функции ───────────────────────────────────────────────────

def get_mtime(path: Path) -> datetime | None:
    try:
        return datetime.fromtimestamp(path.stat().st_mtime)
    except:
        return None

def format_age(dt: datetime) -> str:
    delta = datetime.now() - dt
    if delta.days == 0:
        hours = delta.seconds // 3600
        return f"сегодня ({hours}ч назад)" if hours > 0 else "только что"
    elif delta.days == 1:
        return "вчера"
    elif delta.days < 7:
        return f"{delta.days} дн. назад"
    elif delta.days < 30:
        return f"{delta.days // 7} нед. назад"
    else:
        return f"{delta.days} дн. назад {C.WARN}(устарело!){C.RESET}"

def count_images(folder: Path, ext: list) -> tuple[int, datetime | None]:
    """Возвращает (кол-во файлов, дата последнего)"""
    if not folder.exists():
        return 0, None
    files = [f for f in folder.iterdir() if f.suffix.lower() in ext]
    if not files:
        return 0, None
    latest = max(f.stat().st_mtime for f in files)
    return len(files), datetime.fromtimestamp(latest)

def count_csv_rows(path: Path) -> int:
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return max(0, sum(1 for _ in f) - 1)  # минус заголовок
    except:
        return 0

# ── Проверка одного файла/папки ───────────────────────────────────────────────

def check_item(item: dict) -> dict:
    """Возвращает {status, message, missing_path, instruction}"""
    path = BASE / item["path"]
    is_dir = item.get("is_dir", False)
    critical = item.get("critical", True)

    if is_dir:
        ext = item.get("ext", [".jpg", ".jpeg", ".png"])
        min_files = item.get("min_files", 1)
        count, latest = count_images(path, ext)

        if not path.exists() or count == 0:
            return {
                "status": "missing",
                "critical": critical,
                "count": 0,
                "path": path,
                "instruction": item["instruction"],
                "label": item["label"],
            }
        elif count < min_files:
            age_str = format_age(latest) if latest else "неизвестно"
            return {
                "status": "low",
                "critical": critical,
                "count": count,
                "min": min_files,
                "age": age_str,
                "path": path,
                "instruction": item["instruction"],
                "label": item["label"],
            }
        else:
            age_str = format_age(latest) if latest else "неизвестно"
            stale = latest and (datetime.now() - latest).days > STALE_DAYS
            return {
                "status": "stale" if stale else "ok",
                "critical": critical,
                "count": count,
                "age": age_str,
                "path": path,
                "label": item["label"],
            }
    else:
        # Обычный файл
        if not path.exists():
            return {
                "status": "missing",
                "critical": critical,
                "path": path,
                "instruction": item["instruction"],
                "example": item.get("example"),
                "label": item["label"],
            }
        mtime = get_mtime(path)
        age_str = format_age(mtime) if mtime else "неизвестно"
        stale = mtime and (datetime.now() - mtime).days > STALE_DAYS

        # Для CSV — считаем строки
        extra = ""
        if path.suffix == ".csv":
            rows = count_csv_rows(path)
            extra = f"  ({rows} отзывов)"

        # Для JSON — проверяем валидность
        if path.suffix == ".json":
            try:
                with open(path, encoding="utf-8") as f:
                    json.load(f)
                extra = "  (JSON валиден)"
            except:
                return {
                    "status": "broken",
                    "critical": critical,
                    "path": path,
                    "label": item["label"],
                    "instruction": "Файл повреждён. Удали и запусти download_all_cards.py заново.",
                }

        return {
            "status": "stale" if stale else "ok",
            "critical": critical,
            "age": age_str + extra,
            "path": path,
            "label": item["label"],
        }

# ── Главная проверка ──────────────────────────────────────────────────────────

def run_checks() -> tuple[list, list, list]:
    """Возвращает (missing_critical, missing_optional, warnings)"""
    missing_critical = []
    missing_optional = []
    warnings = []

    print(f"\n{C.BOLD}{'='*60}{C.RESET}")
    print(f"{C.BOLD}  PREFLIGHT CHECK — Анализ ЦА Румбокс{C.RESET}")
    print(f"  Проект: {C.CYAN}{BASE}{C.RESET}")
    print(f"  Время:  {datetime.now().strftime('%d.%m.%Y %H:%M')}")
    print(f"{C.BOLD}{'='*60}{C.RESET}\n")

    for section, items in REQUIRED.items():
        print(f"{C.BOLD}  {section}{C.RESET}")

        for item in items:
            result = check_item(item)
            label = result["label"]
            status = result["status"]

            if status == "ok":
                ok(f"{label}  {C.DIM}[{result['age']}]{C.RESET}")

            elif status == "stale":
                warn(f"{label}  {C.WARN}[{result['age']}]{C.RESET}")
                warnings.append(result)

            elif status == "low":
                warn(f"{label}  {C.WARN}[{result['count']} файлов, нужно ≥{result['min']}]{C.RESET}")
                if result["critical"]:
                    missing_critical.append(result)
                else:
                    missing_optional.append(result)

            elif status in ("missing", "broken"):
                if result["critical"]:
                    err(f"{label}  {C.ERR}[НЕТ — обязательный]{C.RESET}")
                    missing_critical.append(result)
                else:
                    warn(f"{label}  {C.DIM}[нет — необязательный]{C.RESET}")
                    missing_optional.append(result)

        print()

    return missing_critical, missing_optional, warnings


def show_instructions(missing_critical: list, missing_optional: list):
    """Показывает точные инструкции куда что класть"""

    if not missing_critical and not missing_optional:
        return

    print(f"{C.BOLD}{'='*60}{C.RESET}")
    print(f"{C.BOLD}  ЧТО НУЖНО СДЕЛАТЬ{C.RESET}")
    print(f"{C.BOLD}{'='*60}{C.RESET}\n")

    all_missing = missing_critical + missing_optional
    for i, item in enumerate(all_missing, 1):
        status = item["status"]
        critical_badge = f"{C.ERR}[ОБЯЗАТЕЛЬНО]{C.RESET}" if item["critical"] else f"{C.DIM}[желательно]{C.RESET}"

        print(f"  {C.BOLD}{i}. {item['label']}{C.RESET}  {critical_badge}")
        print()

        # Точный путь
        path = item["path"]
        if path.is_dir() or not path.suffix:
            print(f"     {C.CYAN}📁 Папка:{C.RESET}")
            print(f"        {C.BOLD}{path}{C.RESET}")
        else:
            print(f"     {C.CYAN}📄 Файл:{C.RESET}")
            print(f"        {C.BOLD}{path}{C.RESET}")

        print()

        # Инструкция
        if "instruction" in item:
            print(f"     {C.CYAN}Как получить:{C.RESET}")
            for line in item["instruction"].split("\n"):
                print(f"        {line}")
        print()

        # Пример содержимого
        if item.get("example"):
            print(f"     {C.CYAN}Пример содержимого:{C.RESET}")
            for line in item["example"].split("\n"):
                print(f"        {C.DIM}{line}{C.RESET}")
        print()

        if i < len(all_missing):
            print(f"  {C.DIM}{'─'*56}{C.RESET}\n")


def show_result(missing_critical: list, missing_optional: list, warnings: list):
    """Итог и следующий шаг"""

    print(f"{C.BOLD}{'='*60}{C.RESET}")
    print(f"{C.BOLD}  ИТОГ{C.RESET}")
    print(f"{C.BOLD}{'='*60}{C.RESET}\n")

    crit_count = len(missing_critical)
    opt_count  = len(missing_optional)
    warn_count = len(warnings)

    if crit_count == 0 and warn_count == 0:
        print(f"  {C.OK}{C.BOLD}✓ Все данные готовы! Можно запускать агента.{C.RESET}\n")
        show_agent_prompts()

    elif crit_count == 0:
        print(f"  {C.WARN}⚠ Обязательные данные есть, но есть предупреждения:{C.RESET}")
        print(f"     • Устаревших файлов: {warn_count}")
        print(f"     • Необязательных отсутствует: {opt_count}\n")
        print(f"  {C.CYAN}→ Можно запускать агента, но рекомендуется обновить устаревшие данные.{C.RESET}\n")
        show_agent_prompts()

    else:
        print(f"  {C.ERR}✗ Не хватает обязательных данных: {crit_count} позиции{C.RESET}\n")
        print(f"  {C.CYAN}→ Выполни инструкции выше, затем перезапусти проверку:{C.RESET}")
        print(f"     {C.BOLD}python scripts/preflight_check.py{C.RESET}\n")


def show_agent_prompts():
    """Готовые промты для запуска агента по шагам"""

    print(f"{C.BOLD}{'='*60}{C.RESET}")
    print(f"{C.BOLD}  ПРОМТЫ ДЛЯ ЗАПУСКА АГЕНТА{C.RESET}")
    print(f"  Копируй по одному в Claude Code или claude.ai")
    print(f"{C.BOLD}{'='*60}{C.RESET}\n")

    # Подсчёт реальных данных для подстановки в промты
    wb_reviews_path = BASE / "data/reviews/wb_reviews.csv"
    review_count = count_csv_rows(wb_reviews_path) if wb_reviews_path.exists() else 0

    wb_lider_count, _ = count_images(BASE / "assets/WB_Lider", [".jpg",".jpeg",".png",".webp"])
    wb_comp_count,  _ = count_images(BASE / "assets/WB_new_konkurent", [".jpg",".jpeg",".png",".webp"])

    steps = [
        ("Системный промт (первым сообщением в новом чате)",
f"""<role>
Ты маркетолог-аналитик маркетплейса Wildberries. Специализируешься на двух вещах:
1. Глубоком анализе целевой аудитории на основе реальных данных
2. Создании продающих карточек товаров, которые конвертируют просмотры в покупки
</role>
<rules>
- Опирайся ТОЛЬКО на данные, которые я предоставляю в этом диалоге
- Не додумывай факты. При неуверенности пиши [предположение]
- Язык: русский
</rules>
Подтверди одной фразой: "Готов. Жду данные о товаре.\""""),

        ("Шаг 1 — Фото товара (загрузи фото из assets/WB_Lider/)",
f"""[прикрепи {wb_lider_count} фото из {BASE / 'assets/WB_Lider'}]

<task>Опиши мой товар на основе фото выше</task>
<output_format>
Назначение / Материал / Первичная ЦА / Ценовой сегмент / Ключевые характеристики / Неочевидные применения
</output_format>"""),

        ("Шаг 2 — Конкуренты (загрузи фото из assets/WB_new_konkurent/)",
f"""[прикрепи {min(wb_comp_count, 10)} фото из {BASE / 'assets/WB_new_konkurent'}]

<task>Проанализируй карточки конкурентов из топа выдачи Wildberries</task>
<output_format>
Для каждого: визуальное отличие / главный акцент / ЦА по подаче
Итог: что делают лучше меня / где я могу обойти
</output_format>"""),

        ("Шаг 3 — Отзывы (загрузи data/reviews/wb_reviews.csv)",
f"""[прикрепи файл {BASE / 'data/reviews/wb_reviews.csv'}]

<task>
Проанализируй таблицу с отзывами на мой товар и товары конкурентов.
Всего отзывов: {review_count if review_count > 0 else '[ПОДСЧИТАЙ]'}
</task>
<output_format>
Что хвалят (топ-7) / На что жалуются (топ-7) / Зачем покупают / Кто покупает / Неожиданные инсайты
</output_format>"""),

        ("Шаг 4 — Сегментация ЦА",
"""<task>
На основе всех данных выдели 7 сегментов ЦА, которые покупают этот товар на WB.
</task>
<output_format>
Таблица: # | Сегмент | Кто это | 3 боли | 3 триггера
После таблицы: какой сегмент доминирует и почему.
</output_format>"""),

        ("Шаг 4.2 — Приоритизация (после этого ТЫ выбираешь сегменты)",
"""<task>Расставь 7 сегментов по приоритету</task>
<output_format>
Высокий приоритет / Средний приоритет / Низкий приоритет — с обоснованием
</output_format>

→ После ответа напиши: "Оставляю в работе сегменты: [перечисли]"\
"""),

        ("Шаги 5–8 — запускай последовательно после выбора сегментов",
"""Шаг 5: <task>Найди боли и триггеры, общие для ВСЕХ активных сегментов (5+5)</task>
Шаг 6: <task>Опиши поведение покупателей каждого активного сегмента на WB (таблица)</task>
Шаг 7: <task>Составь 30 УТП для карточки товара на Wildberries (с группировками по воронке)</task>
Шаг 8: <task>Составь ТЗ на дизайн карточки товара для Wildberries</task>"""),
    ]

    for i, (title, prompt) in enumerate(steps, 1):
        print(f"  {C.BOLD}── Промт {i}: {title}{C.RESET}\n")
        print(f"{C.DIM}{'·'*60}{C.RESET}")
        print(prompt)
        print(f"{C.DIM}{'·'*60}{C.RESET}\n")

    print(f"\n  {C.CYAN}Результаты сохраняй в:{C.RESET}")
    print(f"  {BASE / 'outputs/audience-analysis/'}\n")


# ── Точка входа ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    # Включить цвета в Windows
    if sys.platform == "win32":
        os.system("color")

    missing_critical, missing_optional, warnings = run_checks()
    show_instructions(missing_critical, missing_optional)
    show_result(missing_critical, missing_optional, warnings)
