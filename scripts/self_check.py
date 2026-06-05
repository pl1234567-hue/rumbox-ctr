"""
self_check.py — команда 3: самодиагностика результата перед ответом.

Модуль добавляет проверку в агентов системы.
При сложных задачах (10+ шагов) агент проверяет свой результат
перед финальным выводом.

Использование:
    from scripts.self_check import SelfCheck

    checker = SelfCheck("wb-card-prompt-writer")
    checker.verify_prompt(prompt_text, hypothesis_text)
"""

import re
from pathlib import Path
from datetime import datetime

BASE    = Path(__file__).resolve().parent.parent
LOG_DIR = BASE / "logs"

# ── Правила проверки по типу агента ──────────────────────────────────────────

CHECKS = {

    "wb-card-prompt-writer": [
        {
            "id":    "8worlds_listed",
            "desc":  "Все 8 миров перечислены по именам",
            "test":  lambda text: all(w in text for w in
                        ["Грибной", "Пираты", "Космос", "Подводный",
                         "Цирк", "Аэропорт", "Субмарина", "Кофейный"]),
            "fix":   "Добавить в промт явный список всех 8 миров",
        },
        {
            "id":    "no_english_prompt",
            "desc":  "Промт написан на русском",
            "test":  lambda text: (
                sum(1 for c in text if ord(c) > 1000) >
                sum(1 for c in text if c.isalpha() and ord(c) < 128)
            ),
            "fix":   "Перевести промт на русский язык",
        },
        {
            "id":    "format_34",
            "desc":  "Формат 3:4 указан",
            "test":  lambda text: "3:4" in text or "1024" in text or "1536" in text,
            "fix":   "Добавить: формат 3:4, размер 1024×1536",
        },
        {
            "id":    "no_forbidden",
            "desc":  "Нет запрещённых утверждений",
            "test":  lambda text: not any(w in text.lower() for w in
                        ["многоразов", "гарантирует развитие",
                         "безопасно для любого", "made in china"]),
            "fix":   "Убрать forbidden claims из промта",
        },
        {
            "id":    "750_stickers",
            "desc":  "Число наклеек 750 корректно",
            "test":  lambda text: "750" in text,
            "fix":   "Добавить '750 наклеек' в текстовые элементы промта",
        },
    ],

    "wb-prompt-auditor": [
        {
            "id":    "has_verdict",
            "desc":  "Вердикт указан явно",
            "test":  lambda text: any(v in text for v in ["✅", "⚠️", "❌", "Готов", "Опасен"]),
            "fix":   "Добавить явный вердикт в начало ответа",
        },
        {
            "id":    "has_reason",
            "desc":  "Каждое нарушение имеет объяснение",
            "test":  lambda text: "почему" in text.lower() or "потому" in text.lower() or "риск" in text.lower(),
            "fix":   "Объяснить почему каждое нарушение опасно",
        },
    ],

    "wb-card-result-auditor": [
        {
            "id":    "counted_worlds",
            "desc":  "Миры посчитаны явно",
            "test":  lambda text: bool(re.search(r"[0-9]+ миро", text)),
            "fix":   "Написать точное число найденных миров",
        },
        {
            "id":    "has_verdict",
            "desc":  "Вердикт указан явно",
            "test":  lambda text: any(v in text for v in ["✅", "⚠️", "❌", "тестировать", "исправить"]),
            "fix":   "Добавить явный вердикт",
        },
    ],

    "wb-hypothesis-strategist": [
        {
            "id":    "has_metric",
            "desc":  "У каждой гипотезы есть метрика",
            "test":  lambda text: "CTR" in text or "конверс" in text.lower(),
            "fix":   "Добавить метрику к каждой гипотезе",
        },
        {
            "id":    "has_criteria",
            "desc":  "Есть критерий успеха",
            "test":  lambda text: "%" in text and ("критерий" in text.lower() or "успех" in text.lower()),
            "fix":   "Добавить конкретный числовой критерий успеха",
        },
    ],
}


class SelfCheck:
    def __init__(self, agent_name: str):
        self.agent  = agent_name
        self.rules  = CHECKS.get(agent_name, [])
        LOG_DIR.mkdir(exist_ok=True)
        self._log_f = LOG_DIR / f"{agent_name}.log"

    def _log(self, msg: str):
        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with open(self._log_f, "a", encoding="utf-8") as f:
            f.write(f"[{ts}] {msg}\n")

    def verify(self, text: str, context: str = "") -> tuple[bool, list]:
        """
        Проверяет текст результата по правилам агента.
        Возвращает (all_passed, [failed_checks])
        """
        if not self.rules:
            return True, []

        failed = []
        print(f"\n  Самопроверка [{self.agent}]:")

        for rule in self.rules:
            try:
                passed = rule["test"](text)
            except Exception:
                passed = False

            status = "✓" if passed else "✗"
            print(f"    {status} {rule['desc']}")

            if not passed:
                failed.append(rule)
                self._log(f"✗ {rule['id']}: {rule['desc']} | fix: {rule['fix']}")
            else:
                self._log(f"✓ {rule['id']}: {rule['desc']}")

        all_passed = len(failed) == 0
        if all_passed:
            print(f"    → Все проверки пройдены ✅")
        else:
            print(f"    → Нарушений: {len(failed)}")
            for f in failed:
                print(f"      Исправить: {f['fix']}")

        return all_passed, failed

    def verify_prompt(self, prompt_text: str, hypothesis_text: str = "") -> bool:
        """Удобная обёртка для промптолога."""
        full_text = prompt_text + "\n" + hypothesis_text
        passed, failed = self.verify(full_text)
        return passed

    def add_rule(self, rule_id: str, description: str,
                 test_fn, fix_instruction: str):
        """Добавить новое правило проверки для этого агента."""
        self.rules.append({
            "id":   rule_id,
            "desc": description,
            "test": test_fn,
            "fix":  fix_instruction,
        })
        print(f"  Добавлено правило: {description}")


def demo():
    print("\n=== Демонстрация SelfCheck ===\n")

    checker = SelfCheck("wb-card-prompt-writer")

    good_prompt = """
    Жирный текст «РУМБОКС» тёмно-синий
    750 наклеек, 24 листа, 8 миров
    Формат 3:4, размер 1024×1536
    Грибной мир, Пираты, Космос, Подводный мир,
    Цирк, Аэропорт, Субмарина, Кофейный остров
    Запрещено добавлять другие миры
    """
    print("Тест 1 — хороший промт:")
    checker.verify(good_prompt)

    bad_prompt = """
    Bold text 'RUMBOKS' in dark navy color
    Show 8 different worlds with cute characters
    Portrait format for marketplace
    """
    print("\nТест 2 — плохой промт (английский, нет списка миров):")
    checker.verify(bad_prompt)


if __name__ == "__main__":
    demo()
