# Sirius Gate API

Серверная часть платформы: FastAPI, SQLAlchemy, Alembic. Общее описание проекта
находится в [корневом README](../README.md), подробности — в
[docs/DOCUMENTATION.md](../docs/DOCUMENTATION.md).

## Запуск

Команды выполняются из `backend` в macOS/Linux. Рекомендуется Python 3.12.

```bash
python3 -m venv .venv
.venv/bin/pip install -e '.[test,dev]'
cp .env.example .env
.venv/bin/uvicorn app.main:app --reload --port 8001
```

По умолчанию используется `sqlite:///./sirius_gate.db`, схема создаётся при
старте. Для PostgreSQL задайте
`DATABASE_URL=postgresql+psycopg://user:password@host/database` и примените
миграции командой `.venv/bin/python -m alembic -c alembic.ini upgrade head`.

Настройки читаются из `.env` текущего каталога. Локальный код организатора в
примере — `ORBIT-ADMIN`, ИИ выключен: для задач и песочницы ключи не нужны.
После первой установки можно запускать сервер из корня через `npm run dev:api`.

При `ENVIRONMENT=production` пустые, стандартные учебные и начинающиеся с
`replace-` значения `ORGANIZER_CODE`, `SECURITY_SECRET` и `CODE_HMAC_SECRET`
останавливают запуск. Сценарий `deploy/init-env.sh` из корня проекта создаёт
`.env.production` с независимыми случайными значениями.

## Проверки

```bash
.venv/bin/ruff check .
.venv/bin/ruff format --check .
.venv/bin/python -m pytest
```

Миграции проверяйте на отдельной пустой базе: development создаёт таблицы
напрямую и не записывает версию Alembic. Следующие команды не затрагивают
рабочую базу:

```bash
MIGRATION_CHECK_DIR=$(mktemp -d)
DATABASE_URL="sqlite:///$MIGRATION_CHECK_DIR/check.db" .venv/bin/python -m alembic -c alembic.ini upgrade head
DATABASE_URL="sqlite:///$MIGRATION_CHECK_DIR/check.db" .venv/bin/python -m alembic -c alembic.ini check
```

Стиль и порядок изменения кода описаны в [CODE_STYLE.md](../docs/CODE_STYLE.md).

## Модули

| Модуль | Ответственность |
|---|---|
| `app/main.py` | фабрика приложения |
| `app/api/` | маршруты: `health`, `access`, `contests`, `enrollments`, `participant`, `tasks`, `assistant`, `catalog`, `sandbox` |
| `app/access_codes.py` | персональные коды |
| `app/attempts.py` | попытки, их истечение и seed |
| `app/contest_config.py` | чтение и проверка `task_config` |
| `app/routing.py` | выбор следующего семейства и сложности, seed задачи |
| `app/task_flow.py` | создание, оценка и закрытие задачи |
| `app/events.py` | журнал событий |
| `app/telemetry.py` | текстовый экспорт журнала |
| `app/tasks/` | семейства задач, реестр и director |
| `app/task_support/` | общий контракт семейства, блоки сцены, разбор ответа, каталог и операции песочницы |
| `app/ai/` | ассистент |
| `app/models.py`, `app/schemas.py` | таблицы и схемы API |
| `app/security.py`, `app/dependencies.py` | коды, токены и авторизация |

## Новое семейство задач

1. Создать модуль в `app/tasks/` с генератором, evaluator-ом и записью
   `FAMILY = TaskFamily(...)`.
2. Добавить модуль в `FAMILY_MODULES` в `app/tasks/registry.py`.
3. Написать тесты: детерминизм, проверка эталона, отсутствие скрытых данных в
   `public_state`.

Контракт описан в `app/task_support/family.py`, порядок действий на клиенте — в
разделе 23 документации.

После изменения кода перезапустите API или используйте локальный запуск
с `--reload`. Войдите в веб-приложение как организатор и откройте «Песочницу»:
там можно выбрать семейство, сложность и seed, проверить действия и ответы,
посмотреть эталон и оба состояния задачи. Подробности — в разделе 23.7
документации. Для проверки баллов, адаптации, журнала событий и ИИ создайте
обычный контест.

На хакатоне участники работают со всем исходным кодом платформы. Добавление
семейства — один из вариантов развития; можно также менять API, логику
испытаний, ассистента и обработку данных.
