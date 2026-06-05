"""
loop_guard.py — команда 5: защита от зацикливания.

Утилитарный модуль. Импортируется другими скриптами.
Также содержит функцию patch_scripts() которая добавляет защиту
в существующие скрипты проекта.

Использование в скриптах:
    from scripts.loop_guard import LoopGuard
    guard = LoopGuard("visual_extractor", max_attempts=3)
    with guard.attempt("gpt4o_call"):
        result = call_gpt4o(...)
"""

import os, json, time, functools
from pathlib import Path
from datetime import datetime

BASE    = Path(__file__).resolve().parent.parent
LOG_DIR = BASE / "logs"

class LoopGuard:
    """Защита от зацикливания при вызовах внешних API."""

    def __init__(self, script_name: str, max_attempts: int = 3,
                 delay_seconds: float = 2.0):
        self.script      = script_name
        self.max         = max_attempts
        self.delay       = delay_seconds
        self._counters   = {}
        LOG_DIR.mkdir(exist_ok=True)
        self._log_file   = LOG_DIR / f"{script_name}.log"

    def _log(self, msg: str):
        ts   = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        line = f"[{ts}] {msg}"
        print(f"  {msg}")
        with open(self._log_file, "a", encoding="utf-8") as f:
            f.write(line + "\n")

    class _Attempt:
        def __init__(self, guard, key):
            self.guard = guard
            self.key   = key

        def __enter__(self):
            g = self.guard
            g._counters.setdefault(self.key, 0)
            g._counters[self.key] += 1
            n = g._counters[self.key]
            if n > g.max:
                msg = (f"✗ СТОП: '{self.key}' — превышен лимит {g.max} попыток. "
                       f"Проверь API или подключение.")
                g._log(msg)
                raise RuntimeError(msg)
            if n > 1:
                g._log(f"⚠ Повтор {n}/{g.max}: '{self.key}' — жду {g.delay}с...")
                time.sleep(g.delay)
            return self

        def __exit__(self, exc_type, exc_val, exc_tb):
            if exc_type is None:
                self.guard._counters[self.key] = 0  # сброс при успехе
            return False

    def attempt(self, key: str):
        return self._Attempt(self, key)

    def reset(self, key: str = None):
        if key:
            self._counters[key] = 0
        else:
            self._counters.clear()


def with_retry(max_attempts: int = 3, delay: float = 2.0, script_name: str = "script"):
    """Декоратор: автоматический retry с защитой от зацикливания."""
    def decorator(fn):
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            guard = LoopGuard(script_name, max_attempts, delay)
            last_exc = None
            for attempt in range(1, max_attempts + 1):
                try:
                    return fn(*args, **kwargs)
                except RuntimeError:
                    raise
                except Exception as e:
                    last_exc = e
                    if attempt < max_attempts:
                        print(f"  ⚠ Попытка {attempt}/{max_attempts}: {e}")
                        time.sleep(delay)
                    else:
                        LOG_DIR.mkdir(exist_ok=True)
                        log_f = LOG_DIR / f"{script_name}.log"
                        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        with open(log_f, "a", encoding="utf-8") as f:
                            f.write(f"[{ts}] ✗ {fn.__name__} провалился {max_attempts} раз: {e}\n")
                        raise
            raise last_exc
        return wrapper
    return decorator


def patch_scripts():
    """
    Показывает как добавить защиту в существующие скрипты.
    Запусти: python scripts/loop_guard.py
    """
    print("""
╔══════════════════════════════════════════════════════╗
║  Защита от зацикливания — инструкция                 ║
╚══════════════════════════════════════════════════════╝

Команда 5 реализована как модуль loop_guard.py

Уже защищены:
  Все новые вызовы через with_retry() декоратор

Добавить защиту в visual_extractor.py:

  # В начало файла добавить:
  import sys
  sys.path.insert(0, str(Path(__file__).parent))
  from loop_guard import with_retry

  # Обернуть функцию вызова GPT-4o:
  @with_retry(max_attempts=3, delay=2.0, script_name="visual_extractor")
  def call_gpt4o(client, world_key, files_by_type):
      ...

Добавить в image_watcher.py:

  from loop_guard import LoopGuard

  # В класс ImageHandler:
  self.guard = LoopGuard("image_watcher", max_attempts=3)

  # В метод describe_image():
  with self.guard.attempt("gpt4o"):
      description = describe_image(path, self.client)

Лимиты (рекомендуемые):
  OpenAI API calls:    max_attempts=3, delay=2.0s
  WB API calls:        max_attempts=5, delay=1.0s
  File operations:     max_attempts=2, delay=0.5s
""")


if __name__ == "__main__":
    patch_scripts()

    # Демонстрация
    print("Тест LoopGuard:")
    guard = LoopGuard("test", max_attempts=3, delay=0.1)
    for i in range(5):
        try:
            with guard.attempt("demo"):
                if i < 2:
                    raise ConnectionError(f"Симуляция сбоя {i+1}")
                print(f"  ✓ Успех на попытке {i+1}")
                break
        except RuntimeError as e:
            print(f"  ✗ {e}")
            break
