# Agent Factory — Инструкция по запуску

## 1. Подготовка репозитория

### Создание нового репозитория на GitHub/GitLab
```bash
# 1. Создайте новый пустой репозиторий через веб-интерфейс (GitHub/GitLab)

# 2. Инициализируйте локальный проект
cd your-project
git init

# 3. Добавьте origin вашего репозитория
git remote add origin https://github.com/your-username/your-repo.git

# 4. Скопируйте .kilo/ в новый репозиторий
cp -r AI_test/.kilo ./

# 5. Первый коммит и push
git add .kilo/
git commit -m "feat: init agent factory"
git branch -M main
git push -u origin main
```

## 2. Веточная модель (dev → test → master)

### Создание веток
```bash
# Создайте 3 ветки с первой итерации
git checkout -b dev
git push -u origin dev

git checkout -b test
git push -u origin test

git checkout main    # или master, в зависимости от default branch
git push -u origin main
```

### Веточная модель
| Ветка   | Назначение                                    | Кто пушит       |
|---------|-----------------------------------------------|-----------------|
| `main`  | Стабильный код, только merge из test          | **только пользователь** |
| `test`  | Пройденное ревью + тесты                      | агент (автоматически) |
| `dev`   | Текущая разработка агентов                    | агент (автоматически) |

### Права доступа
- **main**: merge только через PR, требующий approval пользователя
- **test**: auto-merge после успешных тестов → PR в main
- **dev**: свободная работа агентов

## 3. Запуск фабрики агентов

### Способ 1: Ручной запуск по цепочке

#### Шаг 1: Инициализация задачи
Создайте файл `task.md` с описанием задачи:
```markdown
# Task: {{name}}
## Description
{{detailed description}}
## Acceptance Criteria
- Criterion 1
- Criterion 2
```

#### Шаг 2: Запуск аналитика
```bash
# Запускает агента-аналитика для анализа задачи
kilo agent run analyst --task task.md
# Результат: .kilo/output/requirements.md
```

#### Шаг 3: Запуск архитектора
```bash
kilo agent run architect --input requirements.md
# Результат: .kilo/output/architecture.md
```

#### Шаг 4: Запуск разработчика
```bash
kilo agent run developer --input architecture.md --branch dev/{{task-name}}
# Создаётся новая ветка в dev, код пишется туда
```

#### Шаг 5: Запуск ревьюера (автоматически из dev → test)
```bash
kilo agent run reviewer --from dev/{{task-name}} --to test/{{task-name}}
# Результат: .kilo/output/review-report.md
```

#### Шаг 6: Запуск тестировщика (после успешного ревью)
```bash
kilo agent run tester --input review-pass --branch test/{{task-name}}
# Результат: .kilo/output/test-report.md
```

### Способ 2: Полный пайплайн автоматом
```bash
kilo factory run --task task.md --workflow full
# Автоматически прогоняет всю цепочку:
# analyst → architect → developer (dev) → reviewer → tester (test) → PR to main
```

## 4. Agent Manager (Agent Manager sessions)

### Запуск через Agent Manager в Kilo
1. Откройте Kilo/TUI → Agent Manager
2. Нажмите **New Worktree** для изоляции задачи
3. Укажите `baseBranch: dev`
4. Выберите агента по порядку работы

### Создание сессий через CLI
```bash
# Аналитик — анализ новой задачи
kilo session start --agent analyst --base-branch dev --prompt "Анализируй задачу из task.md"

# Архитектор — проектирование решения
kilo session start --agent architect --base-branch dev --prompt "Спроектируй архитектуру по требованиям"

# Разработчик — реализация
kilo session start --agent developer --base-branch dev --prompt "Реализуй решение по архитектуре"
```

## 5. Workflow с ревью и ветками (подробно)

### Полный цикл разработки задачи

```
1. create-task
   ├── Создать task.md
   ├── git checkout -b dev/task-{{name}}
   └── git push origin dev/task-{{name}}

2. analysis (agent: analyst)
   ├── Запуск: kilo factory run-analyst --task task.md
   ├── Выход: .kilo/output/requirements.md
   └── Вопросы пользователю при необходимости

3. design (agent: architect)
   ├── Запуск: kilo factory run-architect --input requirements.md
   ├── Выход: .kilo/output/architecture.md
   └── Вопросы пользователю при критических решениях

4. development (agent: developer)
   ├── git checkout -b dev/task-{{name}}
   ├── Запуск: kilo factory run-developer --input architecture.md
   ├── Код пишется в ветку dev/task-{{name}}
   └── При вопросах → эскалация пользователю

5. review (agent: reviewer)
   ├── PR из dev/task-{{name}} → test/task-{{name}}
   ├── Запуск: kilo factory run-reviewer --pr {{task-name}}
   ├── Если PASS → переход к тестированию
   ├── Если FAIL → fix в ветке dev, повтор до 3 раз
   └── При критических вопросах → эскалация

6. testing (agent: tester)
   ├── git checkout test/task-{{name}}
   ├── Запуск: kilo factory run-tester --branch test/task-{{name}}
   ├── Результат: .kilo/output/test-report.md
   └── Если PASS → PR из test → main

7. merge (user only)
   ├── Пользователь проверяет test-report.md
   ├── Пользователь мержит test → main
   ├── Удаляет ветки task-{{name}} на всех ветках
   └── Архивирует результаты в .kilo/output/archive/
```

### Команды управления ветками

```bash
# Создание рабочей ветки для задачи
git checkout dev
git pull origin dev
git checkout -b dev/task-auth-service
git push origin dev/task-auth-service

# Завершение задачи после успешных тестов
git checkout test
git pull origin test
git checkout -b test/task-auth-service

# Финальный PR в main (требует approval пользователя)
gh pr create --base main --head test/task-auth-service \
  --title "feat: auth service implementation" \
  --body "See .kilo/output/test-report.md for results"

# После merge пользователем — очистка
git checkout dev
git branch -D dev/task-auth-service
git push origin --delete dev/task-auth-service
```

## 6. Скрипт автоматизации (bash/powershell)

### Windows (PowerShell) — run-factory.ps1
```powershell
param(
    [string]$TaskFile = "task.md",
    [string]$TaskName = $(Split-Path $TaskFile -LeafBase)
)

# 1. Создание веток
git checkout dev
git pull origin dev
if (!(git branch --list "dev/task-$TaskName")) {
    git checkout -b "dev/task-$TaskName"
    git push -u origin "dev/task-$TaskName"
}

# 2. Анализ (аналитик)
Write-Host "=== Phase 1: Analysis ===" -ForegroundColor Cyan
& kilo agent run analyst --task $TaskFile
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

# 3. Проектирование (архитектор)
Write-Host "=== Phase 2: Architecture ===" -ForegroundColor Cyan
& kilo agent run architect --input .kilo/output/requirements.md
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

# 4. Разработка
Write-Host "=== Phase 3: Development ===" -ForegroundColor Green
& kilo agent run developer --input .kilo/output/architecture.md
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
git add .
git commit -m "feat: implementation by developer agent"

# 5. Ревью
Write-Host "=== Phase 4: Review ===" -ForegroundColor Yellow
& kilo agent run reviewer --from "dev/task-$TaskName" --to "test/task-$TaskName"
if ($LASTEXITCODE -ne 0) { Write-Host "REVIEW FAILED - fix required" -ForegroundColor Red; exit 1 }

# 6. Тестирование
Write-Host "=== Phase 5: Testing ===" -ForegroundColor Magenta
& kilo agent run tester --branch "test/task-$TaskName"
if ($LASTEXITCODE -ne 0) { Write-Host "TESTS FAILED" -ForegroundColor Red; exit 1 }

# 7. Создание PR
Write-Host "=== Phase 6: Pull Request ===" -ForegroundColor Green
Write-Host "Create PR manually:" -ForegroundColor White
Write-Host "gh pr create --base main --head test/task-$TaskName" -ForegroundColor Cyan

Write-Host "`n=== DONE ===" -ForegroundColor Green
Write-Host "Results in: .kilo/output/" -ForegroundColor Gray
```

## 7. Escalation — вопросы пользователю

Когда агент встречает критический вопрос, он:

1. Останавливает свою работу
2. Отправляет запрос через мастер (пользователя)
3. Ждёт ответа

### Формат вопроса к пользователю
```
[Critical Question] from: {{agent_name}}
Phase: {{phase}}

Question: {{the question}}

Context:
{{relevant context and options}}

Please respond with your choice or additional clarification.
```

## 8. Структура результатов

```
.kilo/output/
├── requirements.md          # Документ требований от аналитика
├── architecture.md          # Архитектура от архитектора
├── dev/                     # Исходный код в ветке dev
│   └── task-{{name}}/
│       ├── src/
│       ├── tests/
│       └── README.md
├── review-report.md         # Отчёт ревьюера кода
├── test-report.md           # Отчёт тестировщика
└── archive/                 # Архив завершённых задач
    └── task-{{name}}/
        ├── all-artifacts.md
        └── merge-commit-hash.txt
```
