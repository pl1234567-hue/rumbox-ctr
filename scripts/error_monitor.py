"""
error_monitor.py — команда 2: мониторинг сбоев за последние 24 часа.

Читает логи всех скриптов, находит ошибки, объясняет как исправить.

Запуск:
    python scripts/error_monitor.py
"""

import os, re, json
from pathlib import Path
from datetime import datetime, timedelta

BASE    = Path(__file__).resolve().parent.parent
LOG_DIR = BASE / "logs"

KNOWN_ERRORS = [
    {
        "pattern": r"OPENAI_API_KEY",
        "title":   "OpenAI API ключ не найден",
        "fix":     "Открой .env файл и добавь: OPENAI_API_KEY=sk-твой-ключ",
        "script":  ".env",
    },
    {
        "pattern": r"RateLimitError|429|rate.limit",
        "title":   "Превышен лимит запросов OpenAI",
        "fix":     "Подожди 1 минуту. Или добавь задержку time.sleep(2) между запросами.",
        "script":  "visual_extractor.py / image_watcher.py",
    },
    {
        "pattern": r"FileNotFoundError|Папка не найдена|не найден",
        "title":   "Файл или папка не найдены",
        "fix":     "Запусти: python scripts/preflight_check.py — покажет что именно отсутствует",
        "script":  "любой скрипт",
    },
    {
        "pattern": r"JSONDecodeError|json.*error|Invalid.*JSON",
        "title":   "Повреждён JSON файл",
        "fix":     "Открой файл манифеста и проверь структуру. Или удали и пересоздай скриптом.",
        "script":  "manifests/*.json",
    },
    {
        "pattern": r"ConnectionError|connection.*refused|timeout",
        "title":   "Нет подключения к API",
        "fix":     "Проверь интернет. Запусти: python scripts/integration_check.py",
        "script":  "image_watcher.py / visual_extractor.py",
    },
    {
        "pattern": r"UnicodeDecodeError|codec.*decode|charmap",
        "title":   "Ошибка кодировки файла",
        "fix":     "Открой файл в Notepad++ и пересохрани в UTF-8 без BOM.",
        "script":  "любой скрипт с чтением файлов",
    },
    {
        "pattern": r"ModuleNotFoundError|No module named",
        "title":   "Не установлена зависимость Python",
        "fix":     "Запусти: pip install openai watchdog python-dotenv",
        "script":  "любой скрипт",
    },
]

def parse_log(log_file: Path, hours: int = 24) -> list:
    errors = []
    cutoff = datetime.now() - timedelta(hours=hours)

    if not log_file.exists():
        return errors

    for line in log_file.read_text(encoding="utf-8", errors="replace").splitlines():
        # Парсим timestamp формата [2026-06-01 14:23:45]
        m = re.match(r"\[(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})\]", line)
        if m:
            try:
                ts = datetime.strptime(m.group(1), "%Y-%m-%d %H:%M:%S")
                if ts >= cutoff and ("✗" in line or "error" in line.lower()
                                     or "ошибка" in line.lower()):
                    errors.append({"time": ts, "line": line, "file": log_file.name})
            except Exception:
                pass
    return errors

def scan_script_outputs() -> list:
    """Сканирует outputs/ на признаки ошибок в последних файлах."""
    issues = []
    outputs_dir = BASE / "outputs"
    if not outputs_dir.exists():
        return issues

    cutoff = datetime.now() - timedelta(hours=24)
    for md_file in sorted(outputs_dir.rglob("*.md")):
        try:
            mtime = datetime.fromtimestamp(md_file.stat().st_mtime)
            if mtime < cutoff:
                continue
            content = md_file.read_text(encoding="utf-8", errors="replace")
            if "❌" in content or "НАРУШЕНИЕ" in content:
                issues.append({
                    "file": str(md_file.relative_to(BASE)),
                    "time": mtime,
                    "note": "Содержит вердикт ❌ или НАРУШЕНИЕ — требует внимания"
                })
        except Exception:
            pass
    return issues

def classify_error(line: str) -> dict | None:
    for err in KNOWN_ERRORS:
        if re.search(err["pattern"], line, re.IGNORECASE):
            return err
    return None

def main():
    print(f"\n{'='*56}")
    print(f"  Error Monitor — rumbox-ctr")
    print(f"  Период: последние 24 часа")
    print(f"  {datetime.now().strftime('%d.%m.%Y  %H:%M')}")
    print(f"{'='*56}\n")

    # Собираем все логи
    all_errors = []
    log_files  = list(LOG_DIR.glob("*.log")) if LOG_DIR.exists() else []

    if not log_files:
        print("  Логов пока нет — скрипты ещё не запускались или не писали в logs/")
    else:
        for log_file in log_files:
            errors = parse_log(log_file)
            all_errors.extend(errors)

    # Сканируем outputs
    output_issues = scan_script_outputs()

    # Выводим
    if not all_errors and not output_issues:
        print("  \033[92m✓ Ошибок за последние 24 часа не найдено\033[0m\n")
    else:
        if all_errors:
            print(f"  Ошибок в логах: {len(all_errors)}\n")
            seen = set()
            for e in all_errors[:10]:
                classification = classify_error(e["line"])
                if classification:
                    key = classification["title"]
                    if key not in seen:
                        seen.add(key)
                        print(f"  \033[91m✗\033[0m  {classification['title']}")
                        print(f"       Скрипт: {classification['script']}")
                        print(f"       Как исправить: {classification['fix']}")
                        print()
                else:
                    print(f"  ✗  {e['time'].strftime('%H:%M')} {e['line'][:80]}")
                    print()

        if output_issues:
            print(f"  Файлов с вердиктом ❌: {len(output_issues)}\n")
            for issue in output_issues:
                print(f"  ⚠  {issue['file']}")
                print(f"     {issue['note']}")
                print()

    # Статистика по скриптам
    print(f"  {'─'*52}")
    print(f"  Статистика запусков:\n")
    scripts = [
        ("diagnostics.py",        LOG_DIR / "diagnostics.log"),
        ("preflight_check.py",    LOG_DIR / "preflight_check.log"),
        ("integration_check.py",  LOG_DIR / "integration_check.log"),
        ("image_watcher.py",      LOG_DIR / "image_watcher.log"),
        ("visual_extractor.py",   LOG_DIR / "visual_extractor.log"),
    ]
    for name, log_f in scripts:
        if log_f.exists():
            lines = log_f.read_text(encoding="utf-8", errors="replace").splitlines()
            total  = len(lines)
            errors = sum(1 for l in lines if "✗" in l or "error" in l.lower())
            print(f"  {name:<28} всего: {total:>3}  ошибок: {errors}")
        else:
            print(f"  {name:<28} не запускался")

    print(f"\n{'='*56}\n")

    # Следующий шаг
    int_check = BASE / "logs/last_integration_check.json"
    if int_check.exists():
        data = json.loads(int_check.read_text(encoding="utf-8"))
        if not data.get("all_ok"):
            print("  ⚠  Последняя проверка интеграций показала проблемы.")
            print("  →  python .\\scripts\\integration_check.py\n")

if __name__ == "__main__":
    if os.sys.platform == "win32":
        os.system("color")
    main()
