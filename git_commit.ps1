# git_commit.ps1 — коммитит все изменения rumbox-ctr
cd C:\Users\pl123\claude-projects\rumbox-ctr

# Добавляем .gitignore если нет
if (-not (Test-Path .gitignore)) {
    @"
.env
*.env
logs/
assets/WB_new_konkurent/
assets/WB_Lider/
assets/Ozon_new_konkurent/
assets/Ozon_Lider/
assets/removed_my_skus/
assets/WB_seo_descriptions/*/page.png
__pycache__/
*.pyc
data/references/.described
data/references/.extracted
"@ | Out-File -Encoding utf8 .gitignore
    Write-Host "Created .gitignore"
}

# Стейджим всё важное
git add CLAUDE.md
git add .claude/
git add knowledge/
git add scripts/error_monitor.py
git add scripts/integration_check.py
git add scripts/loop_guard.py
git add scripts/self_check.py
git add scripts/test_runner.py
git add outputs/prompts/
git add .gitignore

# Показываем что будет закоммичено
Write-Host "`nБудет закоммичено:"
git status --short

# Коммит
git commit -m "feat: CLAUDE.md + .claude/agents + 6 команд надёжности + обновлён MOC

- Добавлен CLAUDE.md — системный промт проекта для Claude Code
- Добавлены 7 субагентов в .claude/agents/ (Sonnet/Opus)
- Добавлены скрипты: error_monitor, integration_check, loop_guard, self_check, test_runner
- Обновлён knowledge/MOC.md — таблицы агентов и скриптов, ключевые числа
- Добавлен .gitignore — исключены .env, логи, бинарные ассеты"

# Пуш
git push origin master

Write-Host "`nГотово! Пуш в GitHub выполнен."
