# Миграция на uv package manager

## Что изменилось

Проект теперь поддерживает современный менеджер пакетов `uv` через `pyproject.toml`.

## Установленные компоненты

- ✅ `uv` 0.8.23 установлен в `/usr/local/bin/uv`
- ✅ `pyproject.toml` создан и настроен
- ✅ Удалены зависимости: `boto3`, `pynamodb`, `botocore`, `moto`
- ✅ Python 3.13.3 (latest) доступен через uv

## Использование uv

### Создание виртуального окружения

```bash
# С последней версией Python (рекомендуется)
uv venv

# С конкретной версией
uv venv --python 3.11
```

### Установка зависимостей

```bash
# Из pyproject.toml
uv sync

# Только production зависимости
uv sync --no-dev

# Добавить новый пакет
uv add package-name

# Добавить dev зависимость
uv add --dev package-name
```

### Запуск команд

```bash
# Запустить скрипт с зависимостями
uv run python script.py

# Запустить pytest
uv run pytest

# Запустить приложение
uv run python fastapi_app.py
```

### Обновление зависимостей

```bash
# Обновить все пакеты
uv sync --upgrade

# Обновить конкретный пакет
uv add package-name@latest
```

## Преимущества uv

- ⚡ **В 10-100 раз быстрее** чем pip/poetry
- 🔒 **Детерминированные сборки** через lock file
- 🐍 **Управление версиями Python** встроено
- 📦 **Современный pyproject.toml** стандарт
- 🎯 **Меньше проблем** с зависимостями

## Структура файлов

```
/srv/ValTarobot/
├── pyproject.toml        # Основная конфигурация проекта
├── uv.lock              # Lock file (генерируется автоматически)
├── requirements.txt     # Старый формат (deprecated)
├── .venv/              # Старое окружение (используется сейчас)
└── .venv-uv/           # Новое окружение uv (для тестов)
```

## Текущий статус

**Сервисы работают на старом `venv`:**
- `/srv/ValTarobot/venv` - используется в production
- Оба сервиса (bot и api) работают стабильно

**uv готов к использованию для разработки:**
```bash
# Пример: обновить зависимости
cd /srv/ValTarobot
uv sync

# Запустить бота в dev режиме
uv run python scripts/start_bot.py
```

## Миграция production на uv (опционально)

Когда будете готовы перейти полностью:

### 1. Обновите systemd сервисы

**valtarobot.service:**
```ini
[Service]
WorkingDirectory=/srv/ValTarobot
ExecStartPre=/usr/local/bin/uv sync --frozen
ExecStart=/usr/local/bin/uv run python /srv/ValTarobot/scripts/start_bot.py
```

**valtarobot-api.service:**
```ini
[Service]
WorkingDirectory=/srv/ValTarobot
ExecStartPre=/usr/local/bin/uv sync --frozen
ExecStart=/usr/local/bin/uv run python /srv/ValTarobot/fastapi_app.py
```

### 2. Перезагрузите сервисы

```bash
sudo systemctl daemon-reload
sudo systemctl restart valtarobot.service valtarobot-api.service
```

### 3. Удалите старый venv (опционально)

```bash
rm -rf /srv/ValTarobot/venv
```

## Документация

- [uv Docs](https://docs.astral.sh/uv/)
- [pyproject.toml Spec](https://peps.python.org/pep-0621/)
- [Python Packaging Guide](https://packaging.python.org/)

## Проблемы и решения

### Проблема: Permission denied для /root/.local/bin/uv

**Решение:** uv скопирован в `/usr/local/bin/uv` для глобального доступа

### Проблема: Сервисы не запускаются с uv run

**Решение:** Нужно создать cache директории для пользователей:
```bash
sudo mkdir -p /var/www/.cache /home/valtarobot/.cache
sudo chown www-data:www-data /var/www/.cache
sudo chown valtarobot:valtarobot /home/valtarobot/.cache
```

## Команды для быстрого старта

```bash
# Проверить статус
uv --version

# Обновить зависимости
cd /srv/ValTarobot && uv sync

# Запустить тесты
uv run pytest

# Добавить новую зависимость
uv add requests

# Посмотреть установленные пакеты
uv pip list
```
