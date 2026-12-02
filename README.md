# ValTarobot

Telegram бот для раскладов Таро с FastAPI backend и PostgreSQL базой данных.

## 🚀 Быстрый старт

### Установка зависимостей с uv

Проект использует [uv](https://docs.astral.sh/uv/) - современный быстрый менеджер пакетов Python.

```bash
# Установка uv
curl -LsSf https://astral.sh/uv/install.sh | sh

# Синхронизация зависимостей
uv sync

# Запуск с uv
uv run python main.py
```

### Альтернативная установка (pip)

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## ⚙️ Конфигурация

Создайте `.env` файл:

```bash
# Telegram
TELEGRAM_TOKEN="your_telegram_bot_token"

# PostgreSQL
DATABASE_URL=postgresql://tarobot:password@localhost:5432/tarobot
USE_POSTGRESQL=True

# OpenAI (опционально)
OPENAI_API_KEY=your_openai_key

# Admin
ADMIN_USERNAME=admin
ADMIN_PASSWORD=your_password
```

## 🗄️ База данных

### Инициализация PostgreSQL

```bash
# Создание базы данных
sudo -u postgres createdb tarobot
sudo -u postgres psql -c "CREATE USER tarobot WITH PASSWORD 'password';"
sudo -u postgres psql -c "GRANT ALL PRIVILEGES ON DATABASE tarobot TO tarobot;"

# Инициализация таблиц и данных
uv run python scripts/init_postgresql.py
```

## 🤖 Запуск бота

### Запуск всего (бот + API)

```bash
uv run python main.py
```

### Только бот

```bash
uv run python scripts/start_bot.py
```

### Только API сервер

```bash
uv run uvicorn fastapi_app:app --host 0.0.0.0 --port 5000
```

## 🧪 Тестирование

```bash
# Unit тесты
uv run pytest

# BDD тесты
uv run behave

# С покрытием
uv run pytest --cov=. --cov-report=html
```

## 🛠️ Разработка

```bash
# Форматирование
uv run black .
uv run isort .

# Линтинг
uv run flake8 .
uv run mypy .
```

## 📦 Структура

```
ValTarobot/
├── bot.py                 # Telegram бот
├── main.py                # Точка входа
├── fastapi_app.py         # FastAPI
├── pyproject.toml         # Зависимости
├── features/              # BDD тесты
├── services/              # Бизнес-логика
├── models/                # Модели данных
└── scripts/               # Утилиты
```

## 🌐 API

- Swagger UI: http://localhost:5000/docs
- Admin Panel: http://localhost:5000/admin

## 📝 Документация

- [BDD Тесты](features/README.md)

## Testing

- Repository-wide testing/TDD guide: `TESTING_TDD_GUIDE.md`
- Stack checklist: `TESTING_CHECKLIST_RUST.md`
- Stack checklist: `TESTING_CHECKLIST_PYTHON.md`
- Stack checklist: `TESTING_CHECKLIST_NODE_TS.md`
