"""
diagnostics.py — полная диагностика проекта rumbox-ctr.

Показывает:
  - какие агенты установлены и в каком состоянии
  - какие файлы базы знаний есть / каких нет
  - какие outputs уже созданы (что уже прогоняли)
  - что заблокировано (нельзя запустить без предыдущего шага)
  - итоговый статус: что можно запустить прямо сейчас

Запуск из корня проекта:
    python ../scripts/diagnostics.py
"""

import os, sys, json
from pathlib import Path
from datetime import datetime

BASE        = Path(__file__).resolve().parent.parent
SKILLS_DIR  = Path(r"C:/Users/pl123/AppData/Roaming") / "Claude" / "skills" / "user"

# Пробуем найти папку скилов
for candidate in [
    Path("/mnt/skills/user"),
    Path.home() / "claude-projects" / "skills" / "user",
    Path("C:/") / "mnt" / "skills" / "user",
]:
    if candidate.exists():
        SKILLS_DIR = candidate
        break

class C:
    OK    = "\033[92m"; WARN  = "\033[93m"; ERR   = "\033[91m"
    BOLD  = "\033[1m";  DIM   = "\033[2m";  RESET = "\033[0m"
    CYAN  = "\033[96m"; BLUE  = "\033[94m"; PURPLE = "\033[95m"

def ok(m):     print(f"  {C.OK}✓{C.RESET}  {m}")
def warn(m):   print(f"  {C.WARN}⚠{C.RESET}  {m}")
def err(m):    print(f"  {C.ERR}✗{C.RESET}  {m}")
def info(m):   print(f"  {C.BLUE}→{C.RESET}  {m}")
def locked(m): print(f"  {C.DIM}🔒{C.RESET} {C.DIM}{m}{C.RESET}")

def age(path: Path) -> str:
    try:
        d = (datetime.now() - datetime.fromtimestamp(path.stat().st_mtime)).days
        if d == 0: return "сегодня"
        if d == 1: return "вчера"
        if d < 7:  return f"{d} дн."
        return f"{d // 7} нед."
    except:
        return "?"

def newest_file(folder: Path, ext="*") -> tuple[Path | None, str]:
    if not folder.exists():
        return None, ""
    files = list(folder.glob(f"**/*.{ext}")) if ext != "*" else list(folder.glob("**/*"))
    files = [f for f in files if f.is_file()]
    if not files:
        return None, ""
    latest = max(files, key=lambda f: f.stat().st_mtime)
    return latest, age(latest)

def count_dir(folder: Path) -> int:
    if not folder.exists(): return 0
    return sum(1 for d in folder.iterdir() if d.is_dir())

# ═══════════════════════════════════════════════════════════════════════════════
# 1. АГЕНТЫ
# ═══════════════════════════════════════════════════════════════════════════════

# Все агенты проекта: имя скила, метка, к какому проекту относится
AGENTS = [
    # CTR-система (основная цепочка)
    {
        "skill":   "wb-ctr-orchestrator",
        "label":   "Оркестратор CTR-системы",
        "project": "rumbox-ctr",
        "chain":   "CTR",
        "step":    0,
        "needs":   [],
        "desc":    "Управляет всей цепочкой. Запускай первым.",
    },
    {
        "skill":   "wb-competitor-analyst",
        "label":   "Конкурентолог",
        "project": "rumbox-ctr",
        "chain":   "CTR",
        "step":    1,
        "needs":   ["assets/WB_new_konkurent", "assets/WB_Lider"],
        "outputs": "outputs/competitor-analysis",
        "desc":    "Анализ фото и паттернов выдачи WB.",
    },
    {
        "skill":   "wb-audience-analyst-rumbox",
        "label":   "Аналитик ЦА (полный, 8 шагов)",
        "project": "rumbox-ctr",
        "chain":   "CTR",
        "step":    2,
        "needs":   [
            "data/input/wb_lider.txt",
            "assets/WB_Lider",
            "assets/WB_seo_descriptions/lider",
            "data/reviews/wb_reviews.csv",
        ],
        "outputs": "outputs/audience-analysis",
        "desc":    "ЦА, боли, триггеры, УТП, ТЗ на дизайн.",
    },
    {
        "skill":   "wb-audience-analyst",
        "label":   "Аналитик ЦА (базовый)",
        "project": "rumbox-ctr",
        "chain":   "CTR",
        "step":    2,
        "needs":   ["outputs/competitor-analysis"],
        "outputs": "outputs/audience-analysis",
        "desc":    "Упрощённая версия — только сегменты и мотивы.",
    },
    {
        "skill":   "wb-hypothesis-strategist",
        "label":   "Гипотезолог",
        "project": "rumbox-ctr",
        "chain":   "CTR",
        "step":    3,
        "needs":   ["outputs/competitor-analysis", "outputs/audience-analysis"],
        "outputs": "outputs/hypotheses",
        "desc":    "Формулирует A/B-гипотезы для теста.",
    },
    {
        "skill":   "wb-card-prompt-writer",
        "label":   "Промптолог",
        "project": "rumbox-ctr",
        "chain":   "CTR",
        "step":    4,
        "needs":   ["outputs/hypotheses", "knowledge/product/product-facts.md"],
        "outputs": "outputs/prompts",
        "desc":    "Пишет промт для генерации карточки.",
    },
    {
        "skill":   "wb-prompt-auditor",
        "label":   "Аудитор промта",
        "project": "rumbox-ctr",
        "chain":   "CTR",
        "step":    5,
        "needs":   ["outputs/prompts", "outputs/hypotheses"],
        "outputs": "outputs/audits",
        "desc":    "Шлюз перед генерацией. Выдаёт ✅/⚠️/❌.",
    },
    {
        "skill":   "wb-card-result-auditor",
        "label":   "Аудитор карточки",
        "project": "rumbox-ctr",
        "chain":   "CTR",
        "step":    6,
        "needs":   ["outputs/final-cards", "outputs/hypotheses"],
        "outputs": "outputs/result-audits",
        "desc":    "Проверяет готовое изображение перед тестом.",
    },
    {
        "skill":   "wb-ab-test-analyst",
        "label":   "Аналитик A/B-теста",
        "project": "rumbox-ctr",
        "chain":   "CTR",
        "step":    7,
        "needs":   ["data/ab-tests", "outputs/hypotheses"],
        "outputs": "outputs/test-analysis",
        "desc":    "Анализ результатов теста + обновление базы знаний.",
    },

    # Вспомогательные агенты
    {
        "skill":   "wb-feedbacks-api",
        "label":   "Агент отзывов WB (API)",
        "project": "oleg-ai-system",
        "chain":   "AUX",
        "step":    0,
        "needs":   [],
        "desc":    "Автоответы на отзывы WB через API.",
    },
    {
        "skill":   "creative-director",
        "label":   "Креативный директор",
        "project": "general",
        "chain":   "AUX",
        "step":    0,
        "needs":   [],
        "desc":    "Брендинг, промты для GPT Image, ТЗ дизайнеру.",
    },
    {
        "skill":   "skill-conductor",
        "label":   "Управление скилами",
        "project": "system",
        "chain":   "SYS",
        "step":    0,
        "needs":   [],
        "desc":    "Создание и редактирование скилов.",
    },
]

def check_agents() -> dict:
    results = {}
    for agent in AGENTS:
        skill_path = SKILLS_DIR / agent["skill"] / "SKILL.md"
        installed  = skill_path.exists()

        # Проверяем зависимости
        missing_deps = []
        for dep in agent.get("needs", []):
            dep_path = BASE / dep
            if not dep_path.exists():
                missing_deps.append(dep)

        # Проверяем выходы (есть ли уже результаты)
        out_path = BASE / agent["outputs"] if "outputs" in agent else None
        out_file, out_age = newest_file(out_path, "md") if out_path else (None, "")
        has_output = out_file is not None

        results[agent["skill"]] = {
            "agent":       agent,
            "installed":   installed,
            "missing_deps": missing_deps,
            "has_output":  has_output,
            "out_age":     out_age,
            "out_file":    out_file,
            "ready":       installed and not missing_deps,
        }
    return results

# ═══════════════════════════════════════════════════════════════════════════════
# 2. БАЗА ЗНАНИЙ
# ═══════════════════════════════════════════════════════════════════════════════

KNOWLEDGE_FILES = [
    ("knowledge/MOC.md",                              "Карта входа",              True),
    ("knowledge/product/product-facts.md",            "Факты товара",             True),
    ("knowledge/product/8-worlds-map.md",             "Карта 8 миров",            True),
    ("knowledge/product/forbidden-claims.md",         "Запрещённые утверждения",  True),
    ("knowledge/audience/audience-segments.md",       "Сегменты ЦА",              True),
    ("knowledge/competitors/search-results-patterns.md", "Паттерны выдачи",       True),
    ("knowledge/ctr/ab-tests-log.md",                 "Журнал A/B-тестов",        True),
    ("knowledge/ctr/failed-hypotheses.md",            "Провалившиеся гипотезы",   True),
    ("knowledge/prompts/prompt-error-checklist.md",   "Чеклист ошибок промта",    True),
    ("knowledge/ctr/winning-patterns.md",             "Выигрышные паттерны",      False),
    ("knowledge/design/first-photo-rules.md",         "Правила первого фото",     False),
    ("knowledge/audience/audience-hypothesis-matrix.md", "Матрица гипотез ЦА",   False),
]

# ═══════════════════════════════════════════════════════════════════════════════
# 3. ДАННЫЕ ПРОЕКТА
# ═══════════════════════════════════════════════════════════════════════════════

DATA_SOURCES = [
    # (путь, метка, обязательный, тип)
    ("data/input/wb_lider.txt",                        "Мои артикулы WB",           True,  "file"),
    ("data/input/wb_competitors.txt",                  "Конкуренты WB",             True,  "file"),
    ("assets/WB_Lider",                                "Фото моих карточек",        True,  "dir"),
    ("assets/WB_new_konkurent",                        "Фото конкурентов",          True,  "dir"),
    ("assets/WB_seo_descriptions/lider",               "SEO моих карточек",         True,  "dir"),
    ("assets/WB_seo_descriptions/competitors",         "SEO конкурентов",           True,  "dir"),
    ("data/manifests/wb_photo_funnel_manifest.json",   "Manifest фотоворонки",      True,  "json"),
    ("data/manifests/wb_seo_screens_manifest.json",    "Manifest SEO",              True,  "json"),
    ("data/reviews/wb_reviews.csv",                    "Отзывы WB",                 True,  "csv"),
    ("data/reviews/ozon_reviews.csv",                  "Отзывы Ozon",               False, "csv"),
    ("data/ab-tests",                                  "Данные A/B-тестов",         False, "dir"),
    ("outputs/final-cards",                            "Готовые карточки",          False, "dir"),
]

# ═══════════════════════════════════════════════════════════════════════════════
# ВЫВОД
# ═══════════════════════════════════════════════════════════════════════════════

def print_header():
    print(f"\n{C.BOLD}{'═'*66}{C.RESET}")
    print(f"{C.BOLD}  ДИАГНОСТИКА ПРОЕКТА — rumbox-ctr{C.RESET}")
    print(f"  Проект:  {C.CYAN}{BASE}{C.RESET}")
    print(f"  Скилы:   {C.CYAN}{SKILLS_DIR}{C.RESET}")
    print(f"  Время:   {datetime.now().strftime('%d.%m.%Y  %H:%M')}")
    print(f"{C.BOLD}{'═'*66}{C.RESET}\n")

def section(title):
    print(f"\n{C.BOLD}  {'─'*60}{C.RESET}")
    print(f"{C.BOLD}  {title}{C.RESET}")
    print(f"{C.BOLD}  {'─'*60}{C.RESET}\n")

def print_agents(results: dict):
    section("АГЕНТЫ CTR-СИСТЕМЫ (цепочка по шагам)")

    chain_agents = [r for r in results.values() if r["agent"]["chain"] == "CTR"]
    chain_agents.sort(key=lambda r: r["agent"]["step"])

    for r in chain_agents:
        a     = r["agent"]
        step  = f"Шаг {a['step']}" if a["step"] > 0 else "Старт"
        label = a["label"]
        desc  = a["desc"]

        if not r["installed"]:
            err(f"[{step}]  {label}")
            print(f"        {C.ERR}Скил не установлен: {a['skill']}/SKILL.md{C.RESET}")
            print(f"        Установи: скопируй папку в {SKILLS_DIR}")

        elif r["missing_deps"]:
            warn(f"[{step}]  {label}  {C.WARN}[ЗАБЛОКИРОВАН]{C.RESET}")
            print(f"        {C.DIM}{desc}{C.RESET}")
            for dep in r["missing_deps"]:
                print(f"        {C.ERR}нет: {dep}{C.RESET}")

        elif r["has_output"]:
            ok(f"[{step}]  {label}  {C.DIM}[уже запускался — {r['out_age']}]{C.RESET}")
            print(f"        {C.DIM}{desc}{C.RESET}")
            if r["out_file"]:
                print(f"        {C.DIM}последний результат: {r['out_file'].name}{C.RESET}")

        else:
            info(f"[{step}]  {label}  {C.OK}[ГОТОВ К ЗАПУСКУ]{C.RESET}")
            print(f"        {C.DIM}{desc}{C.RESET}")

        print()

    section("ВСПОМОГАТЕЛЬНЫЕ АГЕНТЫ")
    aux_agents = [r for r in results.values() if r["agent"]["chain"] in ("AUX", "SYS")]
    for r in aux_agents:
        a = r["agent"]
        proj = f"{C.DIM}[{a['project']}]{C.RESET}"
        if r["installed"]:
            ok(f"{a['label']}  {proj}")
            print(f"        {C.DIM}{a['desc']}{C.RESET}")
        else:
            warn(f"{a['label']}  {proj}  {C.DIM}[не установлен]{C.RESET}")
        print()

def print_knowledge():
    section("БАЗА ЗНАНИЙ (knowledge/)")

    ok_count   = 0
    miss_count = 0

    for rel, label, required in KNOWLEDGE_FILES:
        p = BASE / rel
        if p.exists():
            size  = p.stat().st_size
            a     = age(p)
            ok(f"{label}  {C.DIM}[{a}, {size} байт]{C.RESET}")
            ok_count += 1
        else:
            if required:
                err(f"{label}  {C.ERR}[НЕТ — {rel}]{C.RESET}")
            else:
                warn(f"{label}  {C.DIM}[нет — {rel}]{C.RESET}")
            miss_count += 1

    print()
    print(f"  Итого: {C.OK}{ok_count} файлов{C.RESET}  |  {C.ERR if miss_count else C.DIM}{miss_count} отсутствуют{C.RESET}")

def print_data():
    section("ДАННЫЕ ПРОЕКТА (два слоя)")

    for rel, label, required, kind in DATA_SOURCES:
        p = BASE / rel

        if kind == "file":
            if p.exists():
                lines = sum(1 for _ in p.open(encoding="utf-8", errors="replace"))
                ok(f"{label}  {C.DIM}[{lines} строк, {age(p)}]{C.RESET}")
            elif required:
                err(f"{label}  {C.ERR}[НЕТ]{C.RESET}  →  {rel}")
            else:
                warn(f"{label}  {C.DIM}[нет]{C.RESET}")

        elif kind == "dir":
            if p.exists():
                n = count_dir(p)
                _, a = newest_file(p)
                ok(f"{label}  {C.DIM}[{n} папок, последнее: {a}]{C.RESET}")
            elif required:
                err(f"{label}  {C.ERR}[НЕТ]{C.RESET}  →  {rel}")
            else:
                warn(f"{label}  {C.DIM}[нет]{C.RESET}")

        elif kind == "json":
            if p.exists():
                try:
                    with open(p, encoding="utf-8") as f:
                        data = json.load(f)
                    n = len(data) if isinstance(data, list) else "?"
                    ok(f"{label}  {C.DIM}[{n} записей, {p.stat().st_size // 1024} КБ, {age(p)}]{C.RESET}")
                except:
                    warn(f"{label}  {C.WARN}[ПОВРЕЖДЁН]{C.RESET}  →  {rel}")
            elif required:
                err(f"{label}  {C.ERR}[НЕТ]{C.RESET}  →  {rel}")
            else:
                warn(f"{label}  {C.DIM}[нет]{C.RESET}")

        elif kind == "csv":
            if p.exists():
                rows = max(0, sum(1 for _ in p.open(encoding="utf-8", errors="replace")) - 1)
                ok(f"{label}  {C.DIM}[{rows} отзывов, {age(p)}]{C.RESET}")
            elif required:
                err(f"{label}  {C.ERR}[НЕТ]{C.RESET}  →  {rel}")
            else:
                warn(f"{label}  {C.DIM}[нет]{C.RESET}")

def print_outputs():
    section("OUTPUTS — что уже сделано")

    output_dirs = [
        ("outputs/competitor-analysis", "Анализ конкурентов"),
        ("outputs/audience-analysis",   "Анализ ЦА"),
        ("outputs/hypotheses",          "Гипотезы"),
        ("outputs/prompts",             "Промты для генерации"),
        ("outputs/audits",              "Аудиты промтов"),
        ("outputs/final-cards",         "Готовые карточки"),
        ("outputs/result-audits",       "Аудиты карточек"),
        ("outputs/test-analysis",       "Анализы A/B-тестов"),
    ]

    for rel, label in output_dirs:
        p = BASE / rel
        if p.exists():
            files = list(p.rglob("*.md")) + list(p.rglob("*.png"))
            if files:
                latest = max(files, key=lambda f: f.stat().st_mtime)
                ok(f"{label}  {C.DIM}[{len(files)} файлов, последний: {age(latest)}]{C.RESET}")
            else:
                warn(f"{label}  {C.DIM}[папка есть, файлов нет]{C.RESET}")
        else:
            warn(f"{label}  {C.DIM}[папка не создана]{C.RESET}")

def print_summary(results: dict):
    section("ИТОГ — ЧТО ДЕЛАТЬ ПРЯМО СЕЙЧАС")

    ready     = [r for r in results.values() if r["ready"] and not r["has_output"] and r["agent"]["chain"] == "CTR"]
    blocked   = [r for r in results.values() if r["missing_deps"] and r["agent"]["chain"] == "CTR"]
    done      = [r for r in results.values() if r["has_output"] and r["agent"]["chain"] == "CTR"]
    no_skill  = [r for r in results.values() if not r["installed"]]

    if done:
        print(f"  {C.OK}Уже выполнено ({len(done)} агентов):{C.RESET}")
        for r in sorted(done, key=lambda r: r["agent"]["step"]):
            print(f"    ✓  Шаг {r['agent']['step']}  {r['agent']['label']}  {C.DIM}[{r['out_age']}]{C.RESET}")
        print()

    if ready:
        print(f"  {C.CYAN}Можно запустить прямо сейчас:{C.RESET}")
        for r in sorted(ready, key=lambda r: r["agent"]["step"]):
            a = r["agent"]
            print(f"  {C.OK}→{C.RESET}  Шаг {a['step']}  {C.BOLD}{a['label']}{C.RESET}")
            print(f"        {C.DIM}Промпт: «Запусти {a['skill']}»{C.RESET}")
        print()

    if blocked:
        print(f"  {C.WARN}Заблокировано (нет входных данных):{C.RESET}")
        for r in sorted(blocked, key=lambda r: r["agent"]["step"]):
            a = r["agent"]
            print(f"  {C.WARN}🔒{C.RESET}  Шаг {a['step']}  {a['label']}")
            for dep in r["missing_deps"]:
                print(f"        {C.DIM}нет: {dep}{C.RESET}")
        print()

    if no_skill:
        print(f"  {C.ERR}Скилы не установлены:{C.RESET}")
        for r in no_skill:
            print(f"    ✗  {r['agent']['label']}  ({r['agent']['skill']})")
        print()

    # Главный следующий шаг
    if ready:
        first = sorted(ready, key=lambda r: r["agent"]["step"])[0]
        a     = first["agent"]
        print(f"  {C.BOLD}{'─'*60}{C.RESET}")
        print(f"  {C.BOLD}СЛЕДУЮЩИЙ ШАГ:{C.RESET}")
        print(f"  Шаг {a['step']} — {C.BOLD}{a['label']}{C.RESET}")
        print(f"  Промпт для Claude Code:")
        print(f"  {C.CYAN}Запусти {a['skill']}. Проект в {BASE}{C.RESET}\n")
    elif blocked and not ready:
        first_blocked = sorted(blocked, key=lambda r: r["agent"]["step"])[0]
        a = first_blocked["agent"]
        print(f"  {C.BOLD}{'─'*60}{C.RESET}")
        print(f"  {C.BOLD}СНАЧАЛА НУЖНЫ ДАННЫЕ:{C.RESET}")
        for dep in first_blocked["missing_deps"]:
            p = BASE / dep
            print(f"  {C.CYAN}→  {p}{C.RESET}")
        print(f"\n  Затем: python .\\scripts\\preflight_check.py\n")

# ═══════════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    if sys.platform == "win32":
        os.system("color")

    print_header()
    results = check_agents()
    print_agents(results)
    print_knowledge()
    print_data()
    print_outputs()
    print_summary(results)
