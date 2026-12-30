# ValTarobot - Rust Version

Telegram bot для Таро раскладов, переписанный на Rust для улучшения производительности и надёжности.

## Статус миграции

**Текущая фаза**: Фаза 1 - Инфраструктура ✅ ЗАВЕРШЕНА

### Реализованные фазы:
- [x] **Фаза 1**: Инфраструктура и базовая функциональность

### Планируемые фазы:
- [ ] **Фаза 2**: Команда /start и онбординг
- [ ] **Фаза 3**: Карта дня
- [ ] **Фаза 4**: Индивидуальные расклады
- [ ] **Фаза 5**: Дополнительные функции
- [ ] **Фаза 6**: Тестирование и оптимизация
- [ ] **Фаза 7**: Развёртывание

## Технологии

- **Язык**: Rust 1.75+
- **Telegram Framework**: teloxide 0.13
- **Async Runtime**: tokio 1.40
- **Database**: PostgreSQL через sqlx 0.8
- **HTTP Client**: reqwest 0.12
- **Logging**: tracing + tracing-subscriber

## Структура проекта

```
valtarobot-rust/
├── src/
│   ├── main.rs              # Точка входа
│   ├── config.rs            # Конфигурация из .env
│   ├── error.rs             # Обработка ошибок
│   ├── database/            # Database layer
│   │   ├── pool.rs          # Connection pool
│   │   └── models.rs        # Типы данных
│   ├── bot/                 # Telegram bot
│   │   ├── handlers/        # Обработчики команд
│   │   ├── states.rs        # FSM states
│   │   └── keyboards.rs     # Inline клавиатуры
│   └── services/            # Бизнес-логика
│       ├── user.rs
│       ├── card.rs
│       ├── reading.rs
│       ├── storage.rs
│       ├── message.rs
│       └── openai.rs
├── Cargo.toml               # Зависимости
├── .env.example             # Пример конфигурации
└── README.md
```

## Быстрый старт

### Требования

- Rust 1.75+ (установка: https://rustup.rs/)
- PostgreSQL 14+
- OpenAI API ключ

### Установка

```bash
# 1. Клонируйте репозиторий
git clone <repository-url>
cd valtarobot-rust

# 2. Создайте .env файл
cp .env.example .env
# Отредактируйте .env и добавьте свои токены

# 3. Соберите проект
export RUSTFLAGS=""  # Отключить глобальные rustflags
cargo build

# 4. Запустите
cargo run
```

### Конфигурация

Создайте `.env` файл с следующими переменными:

```env
# Telegram Bot
TELEGRAM_BOT_TOKEN=your_bot_token_here

# Database (PostgreSQL)
DATABASE_URL=postgresql://user:password@host:port/database
DB_MAX_CONNECTIONS=20

# OpenAI
OPENAI_API_KEY=your_openai_api_key_here
OPENAI_MODEL=gpt-4o-mini

# Mini App
MINI_APP_URL=https://your-domain.com/mini-app

# Logging
RUST_LOG=info,valtarobot=debug
```

## Разработка

### Сборка

```bash
# Debug build
export RUSTFLAGS=""
cargo build

# Release build (оптимизированная)
cargo build --release
```

### Тестирование

```bash
# Запуск тестов
cargo test

# С покрытием
cargo tarpaulin --out Html

# Линтер
cargo clippy

# Форматирование
cargo fmt
```

### Логирование

Уровни логирования настраиваются через `RUST_LOG`:

```bash
# Только info
RUST_LOG=info cargo run

# Debug для valtarobot, info для остальных
RUST_LOG=info,valtarobot=debug cargo run

# Всё debug
RUST_LOG=debug cargo run
```

## Производительность

### Цели миграции

- ⚡ Улучшение производительности на **50-70%**
- 💾 Потребление памяти: **< 50MB** (vs ~150MB Python)
- 🔒 Compile-time безопасность
- 📉 Меньше runtime ошибок

### Текущие метрики (Фаза 1)

- Компиляция: ~3-4 минуты (первая сборка)
- Размер бинарника (debug): 81MB
- Время запуска: < 1 секунда
- Потребление памяти: ~10MB (только инфраструктура)

## Известные проблемы

1. **Глобальная cargo конфигурация**: Если у вас есть `~/.cargo/config.toml` с агрессивными оптимизациями (LTO), используйте `export RUSTFLAGS=""` перед сборкой.

2. **Компиляция proc-macro**: Убедитесь, что в профилях cargo не включен LTO для dev builds.

## Сравнение с Python версией

| Метрика | Python (aiogram) | Rust (teloxide) |
|---------|------------------|-----------------|
| Язык | Python 3.11+ | Rust 1.75+ |
| Потребление памяти | ~150MB | < 50MB (цель) |
| Время отклика /start | ~200-300ms | < 100ms (цель) |
| Compile-time проверки | Нет | Да |
| Type safety | Динамическая | Статическая |
| Размер бинарника | N/A | ~15MB (release) |

## Документация

- [Спецификация миграции](../codev/specs/0001-telegram-bot-rust-migration.md)
- [План реализации](../codev/plans/0001-telegram-bot-rust-migration.md)
- [Teloxide Documentation](https://docs.rs/teloxide/)
- [SQLx Documentation](https://docs.rs/sqlx/)

## Лицензия

MIT

## Авторы

ValTarobot Team

---

**Статус**: 🚧 В разработке (Фаза 1/7 завершена)
