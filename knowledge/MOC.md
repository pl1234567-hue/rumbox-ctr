# MOC — Система карточек Румбокс
Точка входа в базу знаний. Агент начинает отсюда.

## Товар
- [[product/product-facts]] — 750 наклеек, 8 миров, 24 листа
- [[product/8-worlds-map]] — карта 8 миров со СТОП-правилами
- [[product/forbidden-claims]] — разрешено и запрещено
- [[product/source-files-index]] — исходники набора (D:\...\Исходники 8_1)

## Целевая аудитория
- [[audience/audience-segments]] — 7 сегментов с мотивами

## Конкуренты
- [[competitors/search-results-patterns]] — паттерны выдачи WB ← обновлено 2026-06

## CTR и тесты
- [[ctr/ab-tests-log]] — журнал A/B тестов
- [[ctr/failed-hypotheses]] — что не сработало
- [[ctr/ctr-benchmark]] — текущие CTR и цели
- [[ctr/winning-patterns]] — выигрышные паттерны (заполняется после тестов)

## Реклама WB
- [[wb/ads-clusters]] — кластеры, CTR по запросам, ставки ← 2026-06

## Промты и генерация
- [[prompts/prompt-audit-checklist]] — живой чеклист 6 блоков с объяснениями
- [[prompts/generation-model-notes]] — GPT Image 2, правило: промт на русском

## Агенты (Claude Code .claude/agents/)
| Агент | Файл | Модель | Когда запускать |
|-------|------|--------|-----------------|
| Конкурентолог | competitor-analyst.md | Sonnet | Первым |
| Аналитик ЦА | audience-analyst.md | Sonnet | После конкурентолога |
| Гипотезолог | hypothesis-strategist.md | Sonnet | После ЦА |
| Промптолог | card-prompt-writer.md | Sonnet | После гипотез |
| Аудитор промта | prompt-auditor.md | Sonnet | Перед генерацией |
| Аудитор карточки | card-result-auditor.md | Sonnet | После генерации |
| Аналитик теста | ab-test-analyst.md | Opus | После теста на WB |

## Скрипты (scripts/)
| Скрипт | Команда | Когда |
|--------|---------|-------|
| Диагностика | `python scripts/diagnostics.py` | Проверка состояния |
| Preflight | `python scripts/preflight_check.py` | Перед запуском агентов |
| Интеграции | `python scripts/integration_check.py` | Ежедневно |
| Ошибки | `python scripts/error_monitor.py` | При сбоях |
| Тест | `python scripts/test_runner.py` | После изменений |
| Вотчер | `python scripts/image_watcher.py` | При новых карточках |
| Извлечение | `python scripts/visual_extractor.py` | Описание исходников |

## Ключевые числа (2026-06)
- CTR «румбокс наклейки»: **6.61%** (цель: 10%+)
- CTR «румбокс наклейки для мальчиков»: **27.33%** (аномально высокий)
- Артикул в работе: **402306226**
