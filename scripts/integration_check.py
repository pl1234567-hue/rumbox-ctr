"""
integration_check.py — команда 4: проверка доступности всех интеграций.

Запуск:
    python scripts/integration_check.py

Добавь в расписание (Task Scheduler Windows) для запуска каждое утро.
"""

import os, sys, json, time
from pathlib import Path
from datetime import datetime

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

BASE    = Path(__file__).resolve().parent.parent
LOG_DIR = BASE / "logs"
LOG_F   = LOG_DIR / "integration_check.log"

def log(msg: str):
    LOG_DIR.mkdir(exist_ok=True)
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}] {msg}"
    print(line)
    with open(LOG_F, "a", encoding="utf-8") as f:
        f.write(line + "\n")

def check_openai() -> tuple[bool, str]:
    try:
        from openai import OpenAI
        key = os.getenv("OPENAI_API_KEY")
        if not key:
            return False, "OPENAI_API_KEY не найден в .env"
        client = OpenAI(api_key=key)
        client.models.list()
        return True, "OK"
    except ImportError:
        return False, "pip install openai"
    except Exception as e:
        return False, str(e)[:80]

def check_source_dir() -> tuple[bool, str]:
    source = Path(r"D:\Документы\Перенос_из_C_2026-05-10\Топотыжки\Исходники 8_1")
    if source.exists():
        count = sum(1 for f in source.iterdir() if f.is_file())
        return True, f"{count} файлов исходников"
    return False, f"Папка исходников не найдена"

def check_project_files() -> tuple[bool, str]:
    required = [
        BASE / "data/input/wb_lider.txt",
        BASE / "data/manifests/wb_seo_screens_manifest.json",
        BASE / "knowledge/MOC.md",
    ]
    missing = [str(f.name) for f in required if not f.exists()]
    if missing:
        return False, f"Нет файлов: {', '.join(missing)}"
    return True, f"{len(required)} ключевых файлов на месте"

def check_env_file() -> tuple[bool, str]:
    env_path = BASE / ".env"
    if not env_path.exists():
        return False, ".env файл не найден — API ключи не загрузятся"
    content = env_path.read_text(encoding="utf-8", errors="replace")
    keys_found = []
    if "OPENAI_API_KEY" in content: keys_found.append("OpenAI")
    if "WB_API_KEY" in content or "WB_TOKEN" in content: keys_found.append("WB")
    if not keys_found:
        return False, ".env пустой — нет ни одного ключа"
    return True, f"Найдены ключи: {', '.join(keys_found)}"

CHECKS = [
    ("OpenAI API",       check_openai),
    ("Исходники набора",  check_source_dir),
    ("Файлы проекта",    check_project_files),
    (".env ключи",       check_env_file),
]

def main():
    print(f"\n{'='*56}")
    print(f"  Integration Check — rumbox-ctr")
    print(f"  {datetime.now().strftime('%d.%m.%Y  %H:%M')}")
    print(f"{'='*56}\n")

    results = []
    for name, fn in CHECKS:
        ok, msg = fn()
        status = "✓" if ok else "✗"
        color  = "\033[92m" if ok else "\033[91m"
        reset  = "\033[0m"
        print(f"  {color}{status}{reset}  {name:<22} {msg}")
        log(f"{status} {name}: {msg}")
        results.append((name, ok, msg))

    failed = [r for r in results if not r[1]]
    print(f"\n{'='*56}")
    if failed:
        print(f"  \033[91m✗ Проблем: {len(failed)}\033[0m")
        for name, _, msg in failed:
            print(f"    • {name}: {msg}")
    else:
        print(f"  \033[92m✓ Все интеграции работают\033[0m")
    print(f"  Лог: {LOG_F}")
    print(f"{'='*56}\n")

    # Сохраняем последний результат как JSON
    result_json = BASE / "logs/last_integration_check.json"
    with open(result_json, "w", encoding="utf-8") as f:
        json.dump({
            "timestamp": datetime.now().isoformat(),
            "results": [{"name": r[0], "ok": r[1], "msg": r[2]} for r in results],
            "all_ok": len(failed) == 0
        }, f, ensure_ascii=False, indent=2)

if __name__ == "__main__":
    if sys.platform == "win32":
        os.system("color")
    main()
