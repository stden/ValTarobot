# Спецификация: Миграция Telegram-бота ValTarobot с Python на Rust

**ID**: 0001
**Тип**: Миграция системы
**Статус**: Черновик
**Создано**: 2025-10-19
**Автор**: Claude (AI Agent)

---

## 1. Общий обзор

### 1.1 Цель миграции

Переписать Telegram-бот ValTarobot с Python (aiogram) на Rust (teloxide) для достижения следующих целей:

- **Производительность**: Уменьшение времени отклика на команды пользователей
- **Безопасность памяти**: Использование системы типов Rust для предотвращения целых классов ошибок
- **Надёжность**: Compile-time гарантии корректности кода
- **Эффективность ресурсов**: Снижение потребления памяти и CPU
- **Масштабируемость**: Подготовка к росту пользовательской базы

### 1.2 Границы проекта

**В рамках миграции**:
- Telegram bot обработчики (команды, callbacks, FSM)
- Интеграция с PostgreSQL базой данных
- Интеграция с OpenAI API
- Базовая логика работы с картами Таро
- Сервисный слой (user, card, reading, message services)

**Вне рамок миграции** (сохраняются на Python):
- FastAPI административный интерфейс
- Svelte Mini-App
- Аналитика и статистика
- Миграция данных (продолжаем использовать существующую PostgreSQL БД)

---

## 2. Анализ текущей системы

### 2.1 Архитектура Python-бота

**Текущий стек**:
- **Framework**: aiogram 3.22.0
- **База данных**: PostgreSQL (через SQLAlchemy 2.0.43)
- **AI**: OpenAI API 2.1.0
- **Runtime**: Python 3.11+
- **Deployment**: Gunicorn + Uvicorn

**Основные компоненты**:

```
ValTarobot (Python)
├── aiogram_handlers.py          # Основные обработчики команд (841 строк)
├── services/                     # Сервисный слой
│   ├── storage_service.py        # Абстракция хранилища
│   ├── card_service.py           # Логика работы с картами
│   ├── reading_service.py        # Создание раскладов
│   ├── user_service.py           # Управление пользователями
│   ├── message_service.py        # Логирование сообщений
│   └── openai_service.py         # Интеграция с OpenAI
├── sqlalchemy_models.py          # ORM модели
├── fastapi_app.py                # Admin API (1259 строк)
├── main.py                       # Точка входа
└── bot.py                        # Инициализация бота
```

**Ключевые функции бота**:

1. **Команды**:
   - `/start` - Регистрация, онбординг, главное меню
   - `/help` - Справка
   - `/daily` - Карта дня (раз в 24 часа)
   - `/history` - История раскладов

2. **Callback handlers**:
   - `daily` - Получение карты дня
   - `custom` - Выбор типа расклада
   - `layout_single` - Расклад на одну карту
   - `layout_three` - Расклад на три карты (прошлое-настоящее-будущее)
   - `layout_celtic` - Кельтский крест (10 карт)
   - `gender_*` - Выбор пола в онбординге

3. **FSM (Finite State Machine)**:
   - `asking_name` - Запрос имени при онбординге
   - `asking_gender` - Запрос пола
   - `choosing_layout` - Выбор типа расклада

4. **Интеграции**:
   - PostgreSQL для хранения пользователей, карт, раскладов, текстов
   - OpenAI GPT для улучшения интерпретаций карт
   - Telegram Web App для мини-приложения

### 2.2 База данных (PostgreSQL)

**Таблицы**:
- `users` - Пользователи Telegram
- `tarot_cards` - Колода карт Таро (78 карт)
- `readings` - История раскладов
- `reading_cards` - Карты в раскладах (связующая таблица)
- `bot_texts` - Локализованные тексты бота
- `buttons` - Конфигурация кнопок
- `openai_prompts` - Промпты для OpenAI
- `message_logs` - Логи сообщений

**Схема данных сохраняется без изменений** - Rust-бот будет работать с той же БД.

### 2.3 Производительность текущей системы

Из анализа кода видны метрики производительности (timing logs):
- Регистрация пользователя: ~50-100ms
- Получение текстов из БД: ~30-50ms
- Создание клавиатуры: ~10-20ms
- Полная обработка `/start`: ~200-300ms

**Цель для Rust-версии**: Сократить время обработки команд на 50-70%.

### 2.4 Объём кода

```
Python codebase:
- Total: ~11,211 строк
- Bot handlers: ~841 строк (aiogram_handlers.py)
- Services: ~800-1000 строк
- FastAPI app: ~1259 строк (не мигрируется)
```

---

## 3. Целевая архитектура (Rust)

### 3.1 Выбор технологий

**Core Framework**: `teloxide 0.13+`
- Самый популярный и активно развивающийся Rust фреймворк для Telegram
- Поддержка FSM из коробки
- Декларативный стиль обработки сообщений через dptree
- Поддержка Telegram Bot API 9.1+
- 700+ проектов используют этот фреймворк

**Database**: `sqlx 0.8+`
- Async PostgreSQL драйвер
- Compile-time проверка SQL-запросов
- Поддержка миграций
- Совместим с tokio runtime

**HTTP Client**: `reqwest 0.12+`
- Для интеграции с OpenAI API
- Async/await support
- Connection pooling

**Сериализация**: `serde 1.0+` + `serde_json 1.0+`
- De-facto стандарт в Rust экосистеме
- Поддержка JSON для OpenAI API

**Async Runtime**: `tokio 1.40+`
- Стандартный выбор для async Rust
- Совместим со всеми выбранными библиотеками

**Environment**: `dotenvy 0.15+`
- Загрузка переменных окружения из `.env`

**Logging**: `tracing 0.1+` + `tracing-subscriber 0.3+`
- Структурированное логирование
- Поддержка async context

### 3.2 Структура проекта

```
valtarobot-rust/
├── Cargo.toml                    # Зависимости проекта
├── .env                          # Конфигурация (не в git)
├── migrations/                   # SQL миграции (sqlx)
│   └── (используем существующую БД)
├── src/
│   ├── main.rs                   # Точка входа
│   ├── config.rs                 # Конфигурация из env
│   ├── bot/                      # Telegram bot логика
│   │   ├── mod.rs
│   │   ├── handlers/             # Обработчики команд
│   │   │   ├── mod.rs
│   │   │   ├── start.rs          # /start + onboarding
│   │   │   ├── daily.rs          # /daily + callback
│   │   │   ├── custom.rs         # Выбор расклада
│   │   │   ├── layouts.rs        # Обработка раскладов
│   │   │   └── help.rs           # /help
│   │   ├── states.rs             # FSM states
│   │   └── keyboards.rs          # Inline клавиатуры
│   ├── services/                 # Бизнес-логика
│   │   ├── mod.rs
│   │   ├── user.rs               # Управление пользователями
│   │   ├── card.rs               # Работа с картами
│   │   ├── reading.rs            # Создание раскладов
│   │   ├── storage.rs            # Тексты и кнопки из БД
│   │   ├── message.rs            # Логирование сообщений
│   │   └── openai.rs             # OpenAI интеграция
│   ├── database/                 # Database layer
│   │   ├── mod.rs
│   │   ├── pool.rs               # Connection pool
│   │   └── models.rs             # Типы данных
│   └── error.rs                  # Обработка ошибок
└── tests/                        # Интеграционные тесты
    ├── integration_tests.rs
    └── fixtures/
```

### 3.3 Типы данных (Rust structs)

```rust
// Основные типы
pub struct User {
    pub telegram_id: i64,
    pub username: Option<String>,
    pub first_name: Option<String>,
    pub last_name: Option<String>,
    pub display_name: Option<String>,
    pub gender: Option<String>,
    pub created_at: DateTime<Utc>,
    pub last_reading_date: Option<DateTime<Utc>>,
    pub onboarding_completed: bool,
}

pub struct TarotCard {
    pub id: i32,
    pub key: String,
    pub name: String,
    pub description: String,
    pub upright_meaning: String,
    pub reversed_meaning: String,
    pub image_url: Option<String>,
}

pub struct Reading {
    pub id: String,
    pub telegram_id: i64,
    pub layout_type: String,
    pub timestamp: DateTime<Utc>,
    pub question: Option<String>,
    pub interpretation: Option<String>,
}

pub struct ReadingCard {
    pub reading_id: String,
    pub card_id: i32,
    pub position: String,
    pub is_reversed: bool,
}
```

### 3.4 FSM (Finite State Machine)

Teloxide поддерживает FSM через dialogue framework:

```rust
#[derive(Clone, Default)]
pub enum OnboardingState {
    #[default]
    Start,
    AskingName,
    AskingGender { name: String },
    Completed,
}

#[derive(Clone, Default)]
pub enum LayoutState {
    #[default]
    Choosing,
    Processing { layout_type: String },
}
```

---

## 4. Этапы миграции

### Фаза 1: Инфраструктура и базовая функциональность
- Создание проекта на Rust
- Настройка sqlx и подключения к PostgreSQL
- Реализация моделей данных
- Базовая конфигурация и логирование
- **Критерий успеха**: Бот подключается к БД и может читать данные

### Фаза 2: Команда /start и онбординг
- Обработчик команды /start
- FSM для онбординга (имя + пол)
- Регистрация пользователей
- Inline клавиатуры
- **Критерий успеха**: Новые пользователи могут пройти онбординг

### Фаза 3: Карта дня
- Команда /daily
- Callback handler для кнопки "Карта дня"
- Проверка доступности (24 часа)
- Интеграция с OpenAI для улучшения интерпретаций
- **Критерий успеха**: Пользователи получают карту дня с AI-интерпретацией

### Фаза 4: Индивидуальные расклады
- Callback handler для выбора типа расклада
- Расклад на одну карту
- Расклад на три карты
- Кельтский крест (10 карт)
- **Критерий успеха**: Все типы раскладов работают корректно

### Фаза 5: Дополнительные функции
- Команда /help
- Команда /history
- Обработка сообщений вне контекста
- Mini App integration (WebAppInfo)
- **Критерий успеха**: Весь функционал Python-бота воспроизведён

### Фаза 6: Тестирование и оптимизация
- Интеграционные тесты
- Load testing
- Оптимизация производительности
- Обработка edge cases
- **Критерий успеха**: Производительность лучше Python на 50%+

### Фаза 7: Развёртывание
- Docker image для Rust-бота
- Обновление systemd юнитов
- Плавный переход (Blue-Green deployment)
- Мониторинг метрик
- **Критерий успеха**: Бот работает в production без ошибок

---

## 5. Технические требования

### 5.1 Функциональные требования

**FR-1**: Бот должен обрабатывать все команды так же, как Python-версия:
- `/start` - Регистрация и главное меню
- `/daily` - Карта дня
- `/help` - Справка
- `/history` - История раскладов

**FR-2**: FSM должен корректно обрабатывать онбординг:
- Запрос имени
- Запрос пола
- Сохранение данных в БД

**FR-3**: Callback handlers должны работать для всех кнопок:
- Карта дня
- Выбор расклада
- Типы раскладов (1/3/10 карт)

**FR-4**: Интеграция с OpenAI должна улучшать интерпретации карт

**FR-5**: Бот должен работать с существующей PostgreSQL БД без миграции данных

### 5.2 Нефункциональные требования

**NFR-1: Производительность**
- Обработка `/start`: < 100ms (улучшение на 60% от Python)
- Получение карты дня: < 150ms (без OpenAI)
- Создание расклада: < 200ms
- Latency p95: < 300ms

**NFR-2: Надёжность**
- Availability: 99.9%
- Автоматический restart при ошибках
- Graceful shutdown
- Обработка всех telegram update без паники

**NFR-3: Масштабируемость**
- Поддержка до 10,000 одновременных пользователей
- Connection pooling для БД (min: 5, max: 20)
- Rate limiting для OpenAI API

**NFR-4: Безопасность**
- Валидация всех входных данных от пользователей
- SQL injection защита (через sqlx compile-time checks)
- Безопасное хранение токенов в environment variables
- HTTPS для OpenAI API

**NFR-5: Обслуживаемость**
- Структурированное логирование (JSON)
- Метрики для мониторинга
- Документированный код
- Понятные сообщения об ошибках

### 5.3 Ограничения

**C-1**: Минимальная версия Rust: 1.75.0 (для async traits)

**C-2**: Telegram Bot API: версия 9.1+ (поддержка mini apps)

**C-3**: PostgreSQL: версия 14+ (существующая БД)

**C-4**: Deployment: Linux (systemd), совместимость с текущим сервером

**C-5**: Backward compatibility: Rust-бот должен работать с данными, созданными Python-ботом

---

## 6. Интеграции

### 6.1 PostgreSQL

**Подключение**:
```
POSTGRES_HOST=138.201.250.178
POSTGRES_PORT=5432
POSTGRES_DB=tarobot
POSTGRES_USER=tarobot
POSTGRES_PASSWORD=<секрет>
```

**Используемые таблицы**:
- `users`
- `tarot_cards`
- `readings`
- `reading_cards`
- `bot_texts`
- `buttons`
- `openai_prompts`
- `message_logs`

**Библиотека**: sqlx с compile-time query verification

### 6.2 OpenAI API

**Endpoint**: `https://api.openai.com/v1/chat/completions`

**Model**: GPT-4o-mini или GPT-4o

**Функция**: Улучшение интерпретаций карт Таро

**Rate limiting**:
- 500 requests/day (free tier)
- Retry с exponential backoff
- Fallback на базовые значения карт при ошибках

### 6.3 Telegram Bot API

**Framework**: teloxide

**Режим**: Long polling (polling mode)

**Webhook**: Опционально для production (требует настройки HTTPS)

**Features**:
- Inline keyboards
- FSM (dialogues)
- Web App Info для mini-app

---

## 7. Обработка ошибок

### 7.1 Стратегия

Rust даёт гарантии безопасности через систему типов. Основные паттерны:

```rust
pub type BotResult<T> = Result<T, BotError>;

#[derive(Debug, thiserror::Error)]
pub enum BotError {
    #[error("Database error: {0}")]
    Database(#[from] sqlx::Error),

    #[error("Telegram API error: {0}")]
    Telegram(#[from] teloxide::RequestError),

    #[error("OpenAI API error: {0}")]
    OpenAI(#[from] reqwest::Error),

    #[error("User not found: {0}")]
    UserNotFound(i64),

    #[error("Card not found: {0}")]
    CardNotFound(i32),
}
```

### 7.2 Обработка в handlers

- **Database errors**: Логировать и отправлять пользователю дружелюбное сообщение
- **Telegram errors**: Retry с экспоненциальной задержкой
- **OpenAI errors**: Fallback на базовые значения карт
- **Validation errors**: Информативные сообщения пользователю

---

## 8. Тестирование

### 8.1 Unit tests

Каждый сервис должен иметь юнит-тесты:
- `services/user.rs`: Тесты регистрации, обновления
- `services/card.rs`: Тесты выбора карт, проверки доступности
- `services/reading.rs`: Тесты создания раскладов

### 8.2 Integration tests

- Тесты обработчиков команд (с mock БД)
- Тесты FSM переходов
- Тесты интеграции с БД (testcontainers)

### 8.3 Manual testing

Checklist для ручного тестирования:
- [ ] `/start` для нового пользователя
- [ ] Онбординг (имя + пол)
- [ ] `/start` для существующего пользователя
- [ ] `/daily` первый раз
- [ ] `/daily` второй раз (должен отклонить)
- [ ] Расклад на 1 карту
- [ ] Расклад на 3 карты
- [ ] Кельтский крест
- [ ] `/history`
- [ ] `/help`
- [ ] Mini app кнопка

---

## 9. Миграция данных

**Не требуется** - Rust-бот будет работать с той же PostgreSQL БД.

### 9.1 Совместимость схемы

Все типы данных в Rust должны соответствовать PostgreSQL схеме:
- `BIGINT` → `i64`
- `INTEGER` → `i32`
- `VARCHAR` → `String`
- `TIMESTAMP` → `chrono::DateTime<Utc>`
- `BOOLEAN` → `bool`

### 9.2 Миграция юзеров

Python и Rust боты могут работать параллельно с одной БД:
- Оба бота читают/пишут в одни таблицы
- Rust использует те же primary keys
- Graceful shutdown Python-бота перед запуском Rust

---

## 10. Развёртывание

### 10.1 Docker образ

```dockerfile
FROM rust:1.75-slim as builder
WORKDIR /app
COPY . .
RUN cargo build --release

FROM debian:bookworm-slim
RUN apt-get update && apt-get install -y libssl3 ca-certificates
COPY --from=builder /app/target/release/valtarobot /usr/local/bin/
CMD ["valtarobot"]
```

### 10.2 Systemd unit

```ini
[Unit]
Description=ValTarobot Rust Telegram Bot
After=network.target postgresql.service

[Service]
Type=simple
User=valtarobot
WorkingDirectory=/srv/ValTarobot-rust
EnvironmentFile=/srv/ValTarobot-rust/.env
ExecStart=/usr/local/bin/valtarobot
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

### 10.3 Переход

**Blue-Green deployment**:
1. Rust-бот развернуть как `valtarobot-rust.service`
2. Тестирование на production данных
3. Остановка Python-бота: `systemctl stop valtarobot.service`
4. Запуск Rust-бота: `systemctl start valtarobot-rust.service`
5. Мониторинг метрик
6. Rollback plan: Restart Python-бота если что-то пойдёт не так

---

## 11. Метрики успеха

### 11.1 Технические метрики

- [ ] **Производительность**: Улучшение на 50%+ по сравнению с Python
- [ ] **Потребление памяти**: < 50MB (vs ~150MB Python)
- [ ] **CPU usage**: < 5% idle, < 30% под нагрузкой
- [ ] **Error rate**: < 0.1%
- [ ] **Test coverage**: > 80%

### 11.2 Пользовательские метрики

- [ ] **Время отклика**: < 300ms p95
- [ ] **Доступность**: 99.9%+ uptime
- [ ] **Пользовательский опыт**: Идентичен Python-версии
- [ ] **Без потери данных**: 100% совместимость с существующими данными

### 11.3 Критерии приёмки

1. ✅ Все команды работают идентично Python-версии
2. ✅ Все расклады (1/3/10 карт) работают корректно
3. ✅ FSM онбординга работает без багов
4. ✅ OpenAI интеграция работает с fallback
5. ✅ Производительность превышает Python на 50%+
6. ✅ Нет regression bugs
7. ✅ Логи структурированы и полезны
8. ✅ Успешное развёртывание в production
9. ✅ Мониторинг показывает стабильную работу
10. ✅ Пользователи не заметили разницы

---

## 12. Риски и митигации

### Риск 1: Сложность async Rust
**Вероятность**: Средняя
**Влияние**: Высокое
**Митигация**:
- Использование teloxide с готовым async runtime
- Изучение примеров из документации
- Постепенная миграция по фазам

### Риск 2: Несовместимость с БД
**Вероятность**: Низкая
**Влияние**: Критическое
**Митигация**:
- Тестирование на копии production БД
- Compile-time проверка SQL через sqlx
- Интеграционные тесты

### Риск 3: Производительность хуже ожиданий
**Вероятность**: Низкая
**Влияние**: Среднее
**Митигация**:
- Benchmark на ранних этапах
- Профилирование с cargo-flamegraph
- Оптимизация запросов к БД

### Риск 4: Сложность поддержки двух кодовых баз
**Вероятность**: Высокая (временно)
**Влияние**: Среднее
**Митигация**:
- Быстрая миграция (4-6 недель)
- Feature freeze на Python-боте
- Документирование различий

### Риск 5: Regression bugs после миграции
**Вероятность**: Средняя
**Влияние**: Высокое
**Митигация**:
- Comprehensive testing suite
- Beta testing с реальными пользователями
- Rollback plan готов

---

## 13. Timeline

**Общая длительность**: 4-6 недель

- **Фаза 1** (Инфраструктура): 3-5 дней
- **Фаза 2** (/start + онбординг): 4-6 дней
- **Фаза 3** (Карта дня): 4-5 дней
- **Фаза 4** (Расклады): 5-7 дней
- **Фаза 5** (Доп. функции): 3-4 дня
- **Фаза 6** (Тестирование): 5-7 дней
- **Фаза 7** (Развёртывание): 2-3 дня

**Буфер на непредвиденные сложности**: 1 неделя

---

## 14. Открытые вопросы

1. **Q**: Нужно ли мигрировать FastAPI админку на Rust (Axum)?
   **A**: Нет, в рамках этой миграции остаётся на Python. Можно рассмотреть позже.

2. **Q**: Webhook или long polling для Telegram?
   **A**: Начинаем с long polling (проще), можем добавить webhook позже.

3. **Q**: Версия Rust в production?
   **A**: Стабильная 1.75+ (или последняя stable на момент развёртывания).

4. **Q**: Logging формат?
   **A**: JSON structured logs для лучшей интеграции с мониторингом.

5. **Q**: Обработка старых DynamoDB данных?
   **A**: Не требуется - бот уже мигрирован на PostgreSQL.

---

## 15. Ссылки и ресурсы

### Документация
- [Teloxide Book](https://docs.rs/teloxide/)
- [SQLx Documentation](https://docs.rs/sqlx/)
- [Telegram Bot API](https://core.telegram.org/bots/api)

### Примеры
- [Teloxide Examples](https://github.com/teloxide/teloxide/tree/master/examples)
- [FSM Example](https://github.com/teloxide/teloxide/blob/master/examples/dialogue.rs)

### Инструменты
- `cargo-watch` - Auto-rebuild при изменениях
- `cargo-flamegraph` - Профилирование
- `sqlx-cli` - Миграции БД

---

## Приложение A: Сравнение кода

### Python (aiogram):
```python
@router.message(CommandStart())
async def start_command(message: Message, state: FSMContext):
    user = message.from_user
    success = register_user_storage(
        telegram_id=user.id,
        username=user.username,
        first_name=user.first_name,
        last_name=user.last_name
    )

    keyboard = []
    daily_button_text = get_button_text("daily_button")
    if daily_button_text:
        keyboard.append([InlineKeyboardButton(
            text=daily_button_text,
            callback_data="daily"
        )])

    reply_markup = InlineKeyboardMarkup(inline_keyboard=keyboard)
    await message.reply("Приветствие", reply_markup=reply_markup)
```

### Rust (teloxide) - предполагаемый код:
```rust
async fn start_command(
    bot: Bot,
    msg: Message,
    db: Arc<PgPool>,
) -> BotResult<()> {
    let user = msg.from();

    register_user(
        &db,
        user.id.0,
        user.username.as_deref(),
        user.first_name.as_deref(),
        user.last_name.as_deref(),
    ).await?;

    let daily_button_text = get_button_text(&db, "daily_button").await?;
    let keyboard = InlineKeyboard::new(vec![
        vec![InlineKeyboardButton::callback(daily_button_text, "daily")]
    ]);

    bot.send_message(msg.chat.id, "Приветствие")
        .reply_markup(keyboard)
        .await?;

    Ok(())
}
```

**Ключевые отличия**:
- Rust: Явная обработка ошибок через `Result` и `?`
- Rust: Типобезопасность (compile-time проверки)
- Rust: Ownership system предотвращает многие классы ошибок
- Python: Более краткий синтаксис, но меньше гарантий

---

## Заключение

Данная спецификация определяет полный план миграции Telegram-бота ValTarobot с Python (aiogram) на Rust (teloxide). Миграция направлена на значительное улучшение производительности, надёжности и безопасности при сохранении полной функциональной совместимости с текущей версией.

Ключевые преимущества Rust-версии:
- ⚡ Производительность: 50-70% улучшение времени отклика
- 🔒 Безопасность: Compile-time гарантии корректности
- 📉 Ресурсы: Меньшее потребление памяти и CPU
- 🎯 Надёжность: Меньше runtime ошибок
- 📈 Масштабируемость: Готовность к росту пользовательской базы

Следующий шаг: Создание плана реализации с разбивкой на конкретные задачи.

---

**Утверждение**: Требуется ревью и одобрение спецификации перед началом реализации.
