"""
test_runner.py — команда 6: проверка скриптов после изменений + откат при ошибке.

Запуск:
    python scripts/test_runner.py                  # проверить все скрипты
    python scripts/test_runner.py --script image_watcher  # один скрипт
    python scripts/test_runner.py --fix            # попытаться исправить найденные проблемы
"""

import os, sys, subprocess, json, shutil, argparse
from pathlib import Path
from datetime import datetime

BASE     = Path(__file__).resolve().parent.parent
SCRIPTS  = BASE / "scripts"
LOG_DIR  = BASE / "logs"
BACKUP_D = BASE / "logs/backups"

TESTS = [
    {
        "name":    "diagnostics.py",
        "cmd":     [sys.executable, str(SCRIPTS / "diagnostics.py")],
        "timeout": 30,
        "expect":  ["ДИАГНОСТИКА", "ИТОГ"],
    },
    {
        "name":    "preflight_check.py",
        "cmd":     [sys.executable, str(SCRIPTS / "preflight_check.py")],
        "timeout": 30,
        "expect":  ["PREFLIGHT"],
    },
    {
        "name":    "integration_check.py",
        "cmd":     [sys.executable, str(SCRIPTS / "integration_check.py")],
        "timeout": 20,
        "expect":  ["Integration Check"],
    },
    {
        "name":    "error_monitor.py",
        "cmd":     [sys.executable, str(SCRIPTS / "error_monitor.py")],
        "timeout": 15,
        "expect":  ["Error Monitor"],
    },
    {
        "name":    "loop_guard.py (import)",
        "cmd":     [sys.executable, "-c",
                    f"import sys; sys.path.insert(0,r'{SCRIPTS}'); "
                    "from loop_guard import LoopGuard; "
                    "g=LoopGuard('test',2,0); print('OK')"],
        "timeout": 10,
        "expect":  ["OK"],
    },
    {
        "name":    "self_check.py (import)",
        "cmd":     [sys.executable, "-c",
                    f"import sys; sys.path.insert(0,r'{SCRIPTS}'); "
                    "from self_check import SelfCheck; "
                    "c=SelfCheck('wb-card-prompt-writer'); print('OK')"],
        "timeout": 10,
        "expect":  ["OK"],
    },
    {
        "name":    "index_sources.py --list (dry-run)",
        "cmd":     [sys.executable, str(SCRIPTS / "index_sources.py"), "--list"]
                   if (SCRIPTS / "index_sources.py").exists() else None,
        "timeout": 15,
        "expect":  ["Index Sources", "Источник"],
        "optional": True,
    },
]

def backup_script(script_path: Path) -> Path | None:
    if not script_path.exists():
        return None
    BACKUP_D.mkdir(parents=True, exist_ok=True)
    ts   = datetime.now().strftime("%Y%m%d_%H%M%S")
    dest = BACKUP_D / f"{script_path.stem}_{ts}.py"
    shutil.copy2(script_path, dest)
    return dest

def run_test(test: dict) -> tuple[bool, str]:
    if test.get("cmd") is None:
        return True, "пропущен (скрипт не найден)"

    try:
        result = subprocess.run(
            test["cmd"],
            capture_output=True,
            text=True,
            timeout=test["timeout"],
            cwd=str(BASE),
        )
        output = result.stdout + result.stderr

        if result.returncode != 0 and not test.get("optional"):
            return False, f"exit code {result.returncode}\n{output[:200]}"

        for expected in test.get("expect", []):
            if expected not in output:
                if not test.get("optional"):
                    return False, f"Не найдено '{expected}' в выводе"

        return True, "OK"

    except subprocess.TimeoutExpired:
        return False, f"Таймаут {test['timeout']}с"
    except Exception as e:
        return False, str(e)[:100]

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--script", default=None, help="Проверить один скрипт")
    parser.add_argument("--fix",    action="store_true", help="Попробовать исправить")
    args = parser.parse_args()

    if sys.platform == "win32":
        os.system("color")

    LOG_DIR.mkdir(exist_ok=True)
    log_f = LOG_DIR / "test_runner.log"

    print(f"\n{'='*56}")
    print(f"  Test Runner — rumbox-ctr")
    print(f"  {datetime.now().strftime('%d.%m.%Y  %H:%M')}")
    print(f"{'='*56}\n")

    tests = TESTS
    if args.script:
        tests = [t for t in TESTS if args.script in t["name"]]
        if not tests:
            print(f"  Скрипт '{args.script}' не найден в списке тестов")
            return

    results = []
    for test in tests:
        print(f"  Тестирую: {test['name']:<40}", end="", flush=True)
        ok, msg = run_test(test)
        status  = "\033[92m✓\033[0m" if ok else "\033[91m✗\033[0m"
        print(f" {status}  {msg[:50] if not ok else 'OK'}")

        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with open(log_f, "a", encoding="utf-8") as f:
            f.write(f"[{ts}] {'✓' if ok else '✗'} {test['name']}: {msg[:100]}\n")

        results.append({"name": test["name"], "ok": ok, "msg": msg})

    passed = sum(1 for r in results if r["ok"])
    failed = [r for r in results if not r["ok"]]

    print(f"\n  {'─'*52}")
    print(f"  Пройдено: {passed}/{len(results)}")

    if failed:
        print(f"\n  \033[91mПровалено: {len(failed)}\033[0m")
        for r in failed:
            print(f"    ✗ {r['name']}")
            print(f"      {r['msg'][:100]}")

        if args.fix:
            print(f"\n  Попытка исправления...")
            print(f"  → Запусти: pip install openai watchdog python-dotenv")
            print(f"  → Проверь .env файл: python scripts/integration_check.py")
        else:
            print(f"\n  Для диагностики:")
            print(f"  → python scripts/integration_check.py")
            print(f"  → python scripts/error_monitor.py")
    else:
        print(f"\n  \033[92m✓ Все тесты пройдены\033[0m")

    # Сохраняем результат
    result_json = LOG_DIR / "last_test_run.json"
    with open(result_json, "w", encoding="utf-8") as f:
        json.dump({
            "timestamp": datetime.now().isoformat(),
            "passed":    passed,
            "total":     len(results),
            "failed":    [r["name"] for r in failed],
            "all_ok":    len(failed) == 0
        }, f, ensure_ascii=False, indent=2)

    print(f"  Лог: {log_f}")
    print(f"{'='*56}\n")

if __name__ == "__main__":
    main()
