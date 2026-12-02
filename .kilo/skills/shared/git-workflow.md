# Git Workflow Skill — GitHub Issues + PR Flow

## Обязательные правила для агентов

### Developer Agent
1. **Перед любым изменением кода** — создай GitHub Issue (через `gh issue create`) с описанием задачи
2. **Коммиты** — каждый коммит привязан к Issue номеру: `feat(email-parser): add mention detection (#42)`
3. **Ветка** — рабочая ветка всегда от `dev`: `git checkout dev && git checkout -b feat/<issue-number>-<short-name>`
4. **Push** — сразу после коммита: `git push -u origin feat/<issue-number>-<short-name>`

### Reviewer Agent
1. **Ревью через PR** — создай PR из `dev/feat/<issue-number>-...` → `test/feature`
2. **Команда**: `gh pr create --base test --head feat/<issue-number>-<name> --title "review: <title>" --body "See commit history for changes"`
3. **Результат** — `.kilo/output/review-report.md` с PASS/FAIL по каждому критерию
4. **Reject** — если FAIL, создай issue для исправлений и верни разработчику

### Tester Agent  
1. **Тесты на test ветке**: `git checkout test/feature && gh run ...` или `pytest tests/`
2. **Результат** — `.kilo/output/test-report.md` с PASS/FAIL по каждому тесту

## GitHub CLI команды (Windows PowerShell)
```powershell
# Создать issue
gh issue create --title "feat: <name>" --body "### Task<br/>..." --label "development"

# Создать PR
gh pr create --base test --head dev/feat/<num>-<name> --title "review: <name>" --body "See commits for details"

# Посмотреть PR
gh pr view <number> --json state,files,statusChecks
```

## Workflow
```
Issue created → dev branch → develop (commit with #N) → push → PR to test → review → merge → main
```
