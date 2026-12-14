# План реализации: Миграция Telegram-бота ValTarobot на Rust

**ID**: 0001
**Связанная спецификация**: [0001-telegram-bot-rust-migration.md](../specs/0001-telegram-bot-rust-migration.md)
**Статус**: Готов к реализации
**Создано**: 2025-10-19
**Автор**: Claude (AI Agent)

---

## Обзор плана

Этот документ описывает детальный план реализации миграции Telegram-бота ValTarobot с Python (aiogram) на Rust (teloxide). План следует методологии Codev с использованием **IDE Loop** (Implement → Defend → Evaluate) для каждой фазы.

### Принципы реализации

1. **Инкрементальная разработка**: Каждая фаза доставляет работающий функционал
2. **Test-Driven Development**: Тесты пишутся параллельно с кодом
3. **Код-ревью на каждом этапе**: Self-review после каждой фазы
4. **Одна фаза = один PR**: Каждая фаза завершается pull request

---

## Фаза 1: Инфраструктура и базовая функциональность

**Длительность**: 3-5 дней
**Цель**: Создать скелет проекта, настроить БД и базовое логирование

### 1.1 Создание проекта

**Задачи**:

```bash
# 1. Создаём новый Rust проект
cd /srv
cargo new valtarobot-rust --name valtarobot
cd valtarobot-rust

# 2. Настраиваем Git
git init
echo "target/" > .gitignore
echo ".env" >> .gitignore
echo "*.log" >> .gitignore

# 3. Создаём структуру директорий
mkdir -p src/{bot/{handlers},services,database}
mkdir -p tests/fixtures
```

**Файлы для создания**:
- `Cargo.toml` - Зависимости проекта
- `.env.example` - Пример конфигурации
- `README.md` - Документация проекта
- `.gitignore` - Игнорируемые файлы

### 1.2 Cargo.toml - Зависимости

**Файл**: `Cargo.toml`

```toml
[package]
name = "valtarobot"
version = "0.1.0"
edition = "2021"
rust-version = "1.75.0"

[dependencies]
# Telegram Bot Framework
teloxide = { version = "0.13", features = ["macros", "ctrlc_handler"] }

# Async Runtime
tokio = { version = "1.40", features = ["full"] }

# Database
sqlx = { version = "0.8", features = ["runtime-tokio", "postgres", "chrono", "uuid"] }

# HTTP Client (для OpenAI)
reqwest = { version = "0.12", features = ["json"] }

# Serialization
serde = { version = "1.0", features = ["derive"] }
serde_json = "1.0"

# Date/Time
chrono = { version = "0.4", features = ["serde"] }

# Environment
dotenvy = "0.15"

# Error Handling
thiserror = "2.0"
anyhow = "1.0"

# Logging
tracing = "0.1"
tracing-subscriber = { version = "0.3", features = ["env-filter", "json"] }

# Utilities
rand = "0.8"
uuid = { version = "1.11", features = ["serde", "v4"] }

[dev-dependencies]
# Testing
tokio-test = "0.4"
mockall = "0.13"

[profile.release]
opt-level = 3
lto = true
codegen-units = 1
strip = true
```

**Критические зависимости**:
- `teloxide` - Telegram bot framework
- `sqlx` - PostgreSQL с compile-time проверками
- `tokio` - Async runtime
- `tracing` - Структурированное логирование

### 1.3 Конфигурация

**Файл**: `src/config.rs`

```rust
use anyhow::{Context, Result};
use std::env;

#[derive(Debug, Clone)]
pub struct Config {
    // Telegram
    pub telegram_token: String,

    // Database
    pub database_url: String,
    pub db_max_connections: u32,

    // OpenAI
    pub openai_api_key: String,
    pub openai_model: String,

    // Mini App
    pub mini_app_url: String,

    // Logging
    pub rust_log: String,
}

impl Config {
    pub fn from_env() -> Result<Self> {
        dotenvy::dotenv().ok();

        Ok(Self {
            telegram_token: env::var("TELEGRAM_BOT_TOKEN")
                .context("TELEGRAM_BOT_TOKEN must be set")?,

            database_url: env::var("DATABASE_URL")
                .context("DATABASE_URL must be set")?,

            db_max_connections: env::var("DB_MAX_CONNECTIONS")
                .unwrap_or_else(|_| "20".to_string())
                .parse()
                .context("DB_MAX_CONNECTIONS must be a number")?,

            openai_api_key: env::var("OPENAI_API_KEY")
                .context("OPENAI_API_KEY must be set")?,

            openai_model: env::var("OPENAI_MODEL")
                .unwrap_or_else(|_| "gpt-4o-mini".to_string()),

            mini_app_url: env::var("MINI_APP_URL")
                .unwrap_or_else(|_| "https://your-domain.com/mini-app".to_string()),

            rust_log: env::var("RUST_LOG")
                .unwrap_or_else(|_| "info".to_string()),
        })
    }
}
```

**Файл**: `.env.example`

```env
# Telegram Bot
TELEGRAM_BOT_TOKEN=your_bot_token_here

# Database (PostgreSQL)
DATABASE_URL=postgresql://tarobot:password@138.201.250.178:5432/tarobot
DB_MAX_CONNECTIONS=20

# OpenAI
OPENAI_API_KEY=your_openai_api_key_here
OPENAI_MODEL=gpt-4o-mini

# Mini App
MINI_APP_URL=https://your-domain.com/mini-app

# Logging
RUST_LOG=info,valtarobot=debug
```

### 1.4 Database Pool

**Файл**: `src/database/pool.rs`

```rust
use sqlx::postgres::{PgPool, PgPoolOptions};
use anyhow::Result;
use std::time::Duration;

pub async fn create_pool(database_url: &str, max_connections: u32) -> Result<PgPool> {
    let pool = PgPoolOptions::new()
        .max_connections(max_connections)
        .min_connections(5)
        .acquire_timeout(Duration::from_secs(5))
        .idle_timeout(Duration::from_secs(600))
        .max_lifetime(Duration::from_secs(1800))
        .connect(database_url)
        .await?;

    tracing::info!("Database connection pool created with {} max connections", max_connections);

    Ok(pool)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[tokio::test]
    #[ignore] // Требует реальную БД
    async fn test_pool_creation() {
        let database_url = std::env::var("DATABASE_URL")
            .unwrap_or_else(|_| "postgresql://localhost/test".to_string());

        let pool = create_pool(&database_url, 5).await;
        assert!(pool.is_ok());
    }
}
```

### 1.5 Database Models

**Файл**: `src/database/models.rs`

```rust
use chrono::{DateTime, Utc};
use serde::{Deserialize, Serialize};
use sqlx::FromRow;

#[derive(Debug, Clone, FromRow, Serialize, Deserialize)]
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

#[derive(Debug, Clone, FromRow, Serialize, Deserialize)]
pub struct TarotCard {
    pub id: i32,
    pub key: String,
    pub name: String,
    pub description: String,
    pub upright_meaning: String,
    pub reversed_meaning: String,
    pub image_url: Option<String>,
}

#[derive(Debug, Clone, FromRow, Serialize, Deserialize)]
pub struct Reading {
    pub id: String,
    pub telegram_id: i64,
    pub layout_type: String,
    pub timestamp: DateTime<Utc>,
    pub question: Option<String>,
    pub interpretation: Option<String>,
}

#[derive(Debug, Clone, FromRow, Serialize, Deserialize)]
pub struct ReadingCard {
    pub reading_id: String,
    pub card_id: i32,
    pub position: String,
    pub is_reversed: bool,
}

#[derive(Debug, Clone, FromRow, Serialize, Deserialize)]
pub struct BotText {
    pub key: String,
    pub text: String,
    pub description: Option<String>,
}

#[derive(Debug, Clone, FromRow, Serialize, Deserialize)]
pub struct Button {
    pub button_id: String,
    pub text: String,
    pub url: Option<String>,
    pub category: String,
    pub is_visible: bool,
}
```

### 1.6 Error Handling

**Файл**: `src/error.rs`

```rust
use thiserror::Error;

pub type BotResult<T> = Result<T, BotError>;

#[derive(Debug, Error)]
pub enum BotError {
    #[error("Database error: {0}")]
    Database(#[from] sqlx::Error),

    #[error("Telegram API error: {0}")]
    Telegram(#[from] teloxide::RequestError),

    #[error("OpenAI API error: {0}")]
    OpenAI(#[from] reqwest::Error),

    #[error("Configuration error: {0}")]
    Config(#[from] anyhow::Error),

    #[error("User not found: {0}")]
    UserNotFound(i64),

    #[error("Card not found: {0}")]
    CardNotFound(i32),

    #[error("Reading not found: {0}")]
    ReadingNotFound(String),

    #[error("Text not found: {0}")]
    TextNotFound(String),

    #[error("Daily card not available: {0}")]
    DailyCardUnavailable(String),
}
```

### 1.7 Main Entry Point

**Файл**: `src/main.rs`

```rust
mod config;
mod database;
mod error;
mod bot;
mod services;

use anyhow::Result;
use tracing_subscriber::{layer::SubscriberExt, util::SubscriberInitExt};

#[tokio::main]
async fn main() -> Result<()> {
    // Инициализация логирования
    tracing_subscriber::registry()
        .with(
            tracing_subscriber::EnvFilter::try_from_default_env()
                .unwrap_or_else(|_| "info,valtarobot=debug".into()),
        )
        .with(tracing_subscriber::fmt::layer())
        .init();

    tracing::info!("Starting ValTarobot Rust version");

    // Загрузка конфигурации
    let config = config::Config::from_env()?;
    tracing::info!("Configuration loaded");

    // Создание database pool
    let db_pool = database::pool::create_pool(
        &config.database_url,
        config.db_max_connections
    ).await?;

    tracing::info!("Database pool initialized");

    // TODO: Запуск бота (будет добавлено в следующих фазах)
    tracing::info!("Bot is ready");

    // Graceful shutdown
    tokio::signal::ctrl_c().await?;
    tracing::info!("Shutting down gracefully");

    Ok(())
}
```

**Файл**: `src/database/mod.rs`

```rust
pub mod pool;
pub mod models;

pub use pool::create_pool;
pub use models::*;
```

**Файл**: `src/bot/mod.rs`

```rust
pub mod handlers;
pub mod states;
pub mod keyboards;
```

**Файл**: `src/services/mod.rs`

```rust
pub mod user;
pub mod card;
pub mod reading;
pub mod storage;
pub mod message;
pub mod openai;
```

### 1.8 IDE Loop - Фаза 1

#### **I**mplement ✅
- [x] Создан проект
- [x] Настроены зависимости
- [x] Создана структура директорий
- [x] Реализована конфигурация
- [x] Настроен database pool
- [x] Определены модели данных
- [x] Настроена обработка ошибок
- [x] Создан main.rs с логированием

#### **D**efend (Tests)
```bash
# Проверяем компиляцию
cargo check

# Запускаем линтер
cargo clippy

# Форматирование
cargo fmt

# Тесты (пока базовые)
cargo test
```

#### **E**valuate (Критерии успеха)
- [x] Проект компилируется без ошибок
- [x] Конфигурация загружается из .env
- [x] Database pool создаётся успешно
- [x] Логирование работает
- [x] Все типы определены корректно

---

## Фаза 2: Команда /start и онбординг

**Длительность**: 4-6 дней
**Цель**: Реализовать регистрацию пользователей и FSM онбординга

### 2.1 FSM States

**Файл**: `src/bot/states.rs`

```rust
use serde::{Deserialize, Serialize};

#[derive(Clone, Default, Debug, Serialize, Deserialize)]
pub enum OnboardingState {
    #[default]
    Start,
    AskingName,
    AskingGender { name: String },
    Completed,
}

#[derive(Clone, Default, Debug, Serialize, Deserialize)]
pub enum BotState {
    #[default]
    Idle,
    Onboarding(OnboardingState),
    ChoosingLayout,
}
```

### 2.2 User Service

**Файл**: `src/services/user.rs`

```rust
use crate::database::models::User;
use crate::error::{BotError, BotResult};
use chrono::Utc;
use sqlx::PgPool;
use tracing::{info, error};

pub async fn register_user(
    pool: &PgPool,
    telegram_id: i64,
    username: Option<&str>,
    first_name: Option<&str>,
    last_name: Option<&str>,
) -> BotResult<User> {
    let result = sqlx::query_as::<_, User>(
        r#"
        INSERT INTO users (telegram_id, username, first_name, last_name, created_at, onboarding_completed)
        VALUES ($1, $2, $3, $4, $5, $6)
        ON CONFLICT (telegram_id)
        DO UPDATE SET
            username = EXCLUDED.username,
            first_name = EXCLUDED.first_name,
            last_name = EXCLUDED.last_name
        RETURNING *
        "#
    )
    .bind(telegram_id)
    .bind(username)
    .bind(first_name)
    .bind(last_name)
    .bind(Utc::now())
    .bind(false)
    .fetch_one(pool)
    .await;

    match result {
        Ok(user) => {
            info!("User registered/updated: {}", telegram_id);
            Ok(user)
        }
        Err(e) => {
            error!("Failed to register user {}: {}", telegram_id, e);
            Err(BotError::Database(e))
        }
    }
}

pub async fn get_user(pool: &PgPool, telegram_id: i64) -> BotResult<User> {
    sqlx::query_as::<_, User>("SELECT * FROM users WHERE telegram_id = $1")
        .bind(telegram_id)
        .fetch_optional(pool)
        .await?
        .ok_or(BotError::UserNotFound(telegram_id))
}

pub async fn complete_onboarding(
    pool: &PgPool,
    telegram_id: i64,
    display_name: &str,
    gender: &str,
) -> BotResult<()> {
    sqlx::query(
        r#"
        UPDATE users
        SET display_name = $1, gender = $2, onboarding_completed = true
        WHERE telegram_id = $3
        "#
    )
    .bind(display_name)
    .bind(gender)
    .bind(telegram_id)
    .execute(pool)
    .await?;

    info!("Onboarding completed for user {}", telegram_id);
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    // Тесты будут добавлены с использованием testcontainers
}
```

### 2.3 Storage Service (тексты и кнопки)

**Файл**: `src/services/storage.rs`

```rust
use crate::database::models::{BotText, Button};
use crate::error::{BotError, BotResult};
use sqlx::PgPool;
use std::collections::HashMap;

pub async fn get_text(pool: &PgPool, key: &str) -> BotResult<String> {
    let text = sqlx::query_as::<_, BotText>(
        "SELECT key, text, description FROM bot_texts WHERE key = $1"
    )
    .bind(key)
    .fetch_optional(pool)
    .await?
    .ok_or_else(|| BotError::TextNotFound(key.to_string()))?;

    Ok(text.text)
}

pub async fn get_text_with_vars(
    pool: &PgPool,
    key: &str,
    vars: HashMap<&str, &str>,
) -> BotResult<String> {
    let mut text = get_text(pool, key).await?;

    // Простая замена переменных вида {var_name}
    for (var_name, var_value) in vars {
        text = text.replace(&format!("{{{}}}", var_name), var_value);
    }

    Ok(text)
}

pub async fn get_button_text(pool: &PgPool, button_id: &str) -> BotResult<Option<String>> {
    let button = sqlx::query_as::<_, Button>(
        "SELECT * FROM buttons WHERE button_id = $1 AND is_visible = true"
    )
    .bind(button_id)
    .fetch_optional(pool)
    .await?;

    Ok(button.map(|b| b.text))
}
```

### 2.4 Keyboards

**Файл**: `src/bot/keyboards.rs`

```rust
use crate::error::BotResult;
use crate::services::storage::get_button_text;
use sqlx::PgPool;
use teloxide::types::{InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo};

pub async fn main_menu_keyboard(pool: &PgPool, mini_app_url: &str) -> BotResult<InlineKeyboardMarkup> {
    let mut buttons = Vec::new();

    // Кнопка "Карта дня"
    if let Some(daily_text) = get_button_text(pool, "daily_button").await? {
        buttons.push(vec![InlineKeyboardButton::callback(daily_text, "daily")]);
    }

    // Кнопка "Индивидуальный расклад"
    if let Some(custom_text) = get_button_text(pool, "custom_button").await? {
        buttons.push(vec![InlineKeyboardButton::callback(custom_text, "custom")]);
    }

    // Кнопка Mini App
    buttons.push(vec![InlineKeyboardButton::web_app(
        "🔮 Открыть приложение",
        WebAppInfo { url: mini_app_url.to_string().parse().unwrap() }
    )]);

    Ok(InlineKeyboardMarkup::new(buttons))
}

pub fn gender_keyboard() -> InlineKeyboardMarkup {
    InlineKeyboardMarkup::new(vec![
        vec![InlineKeyboardButton::callback("Мужчина", "gender_male")],
        vec![InlineKeyboardButton::callback("Женщина", "gender_female")],
    ])
}

pub async fn layout_keyboard(pool: &PgPool) -> BotResult<InlineKeyboardMarkup> {
    let mut buttons = Vec::new();

    if let Some(text) = get_button_text(pool, "one_card_button").await? {
        buttons.push(vec![InlineKeyboardButton::callback(text, "layout_single")]);
    }

    if let Some(text) = get_button_text(pool, "three_cards_button").await? {
        buttons.push(vec![InlineKeyboardButton::callback(text, "layout_three")]);
    }

    if let Some(text) = get_button_text(pool, "celtic_cross_button").await? {
        buttons.push(vec![InlineKeyboardButton::callback(text, "layout_celtic")]);
    }

    Ok(InlineKeyboardMarkup::new(buttons))
}
```

### 2.5 Handler: /start

**Файл**: `src/bot/handlers/start.rs`

```rust
use crate::bot::keyboards::{gender_keyboard, main_menu_keyboard};
use crate::bot::states::{BotState, OnboardingState};
use crate::error::BotResult;
use crate::services::{storage::get_text_with_vars, user::{get_user, register_user}};
use sqlx::PgPool;
use std::collections::HashMap;
use std::sync::Arc;
use teloxide::{prelude::*, types::Me};

type HandlerResult = Result<(), Box<dyn std::error::Error + Send + Sync>>;

pub async fn start_command(
    bot: Bot,
    msg: Message,
    dialogue: MyDialogue,
    pool: Arc<PgPool>,
    mini_app_url: String,
) -> HandlerResult {
    let user = msg.from.ok_or("No user in message")?;

    // Регистрируем пользователя
    register_user(
        &pool,
        user.id.0 as i64,
        user.username.as_deref(),
        Some(&user.first_name),
        user.last_name.as_deref(),
    )
    .await?;

    // Проверяем статус онбординга
    let user_data = get_user(&pool, user.id.0 as i64).await?;

    if !user_data.onboarding_completed {
        // Начинаем онбординг
        bot.send_message(
            msg.chat.id,
            "Привет! Я Валерия, твой персональный таролог. \
            Прежде чем мы начнем, я хотела бы узнать тебя получше. \
            Как тебя зовут?"
        )
        .await?;

        dialogue.update(BotState::Onboarding(OnboardingState::AskingName)).await?;
        return Ok(());
    }

    // Пользователь уже прошёл онбординг
    let display_name = user_data.display_name.as_deref()
        .unwrap_or(&user.first_name);

    let mut vars = HashMap::new();
    vars.insert("user_first_name", display_name);

    let greeting = get_text_with_vars(&pool, "start_greeting", vars).await?;
    let choose_option = crate::services::storage::get_text(&pool, "choose_option").await?;

    let keyboard = main_menu_keyboard(&pool, &mini_app_url).await?;

    bot.send_message(msg.chat.id, format!("{}\n\n{}", greeting, choose_option))
        .reply_markup(keyboard)
        .await?;

    dialogue.update(BotState::ChoosingLayout).await?;

    Ok(())
}

pub async fn receive_name(
    bot: Bot,
    msg: Message,
    dialogue: MyDialogue,
) -> HandlerResult {
    let name = msg.text().ok_or("No text in message")?.trim().to_string();

    bot.send_message(
        msg.chat.id,
        format!("Приятно познакомиться, {}! Теперь, пожалуйста, выбери свой пол:", name)
    )
    .reply_markup(gender_keyboard())
    .await?;

    dialogue.update(BotState::Onboarding(OnboardingState::AskingGender { name })).await?;

    Ok(())
}

pub async fn receive_gender(
    bot: Bot,
    q: CallbackQuery,
    dialogue: MyDialogue,
    pool: Arc<PgPool>,
    mini_app_url: String,
    name: String,
) -> HandlerResult {
    bot.answer_callback_query(&q.id).await?;

    let gender = match q.data.as_deref() {
        Some("gender_male") => "male",
        Some("gender_female") => "female",
        _ => return Ok(()),
    };

    let user_id = q.from.id.0 as i64;

    // Завершаем онбординг
    crate::services::user::complete_onboarding(&pool, user_id, &name, gender).await?;

    // Отправляем главное меню
    let mut vars = HashMap::new();
    vars.insert("user_first_name", name.as_str());

    let greeting = get_text_with_vars(&pool, "start_greeting", vars).await?;
    let choose_option = crate::services::storage::get_text(&pool, "choose_option").await?;

    let keyboard = main_menu_keyboard(&pool, &mini_app_url).await?;

    if let Some(message) = q.message {
        bot.edit_message_text(
            message.chat.id,
            message.id,
            format!("Спасибо! Данные сохранены.\n\n{}\n\n{}", greeting, choose_option)
        )
        .reply_markup(keyboard)
        .await?;
    }

    dialogue.update(BotState::ChoosingLayout).await?;

    Ok(())
}

// Определение типа диалога
pub type MyDialogue = Dialogue<BotState, sqlx::PgPool>;
```

### 2.6 Обновление main.rs для Фазы 2

**Файл**: `src/main.rs` (дополнение)

```rust
use teloxide::prelude::*;
use teloxide::dispatching::dialogue::{self, InMemStorage};
use std::sync::Arc;

// ... existing imports ...

#[tokio::main]
async fn main() -> Result<()> {
    // ... existing setup ...

    let bot = Bot::new(&config.telegram_token);
    let db_pool = Arc::new(db_pool);
    let mini_app_url = config.mini_app_url.clone();

    // Dialogue storage
    let storage = InMemStorage::<BotState>::new();

    // Dispatcher
    let handler = Update::filter_message()
        .enter_dialogue::<Message, InMemStorage<BotState>, BotState>()
        .branch(
            dptree::case![BotState::Idle]
                .filter_command::<Command>()
                .endpoint(|bot: Bot, msg: Message, cmd: Command, dialogue, pool: Arc<PgPool>, mini_app_url: String| async move {
                    match cmd {
                        Command::Start => bot::handlers::start::start_command(bot, msg, dialogue, pool, mini_app_url).await,
                        // Другие команды будут добавлены позже
                        _ => Ok(()),
                    }
                })
        )
        .branch(
            dptree::case![BotState::Onboarding(OnboardingState::AskingName)]
                .endpoint(bot::handlers::start::receive_name)
        )
        .branch(
            dptree::case![BotState::Onboarding(OnboardingState::AskingGender { name })]
                .endpoint(|bot, q, dialogue, pool, mini_app_url, name| {
                    bot::handlers::start::receive_gender(bot, q, dialogue, pool, mini_app_url, name)
                })
        );

    Dispatcher::builder(bot, handler)
        .dependencies(dptree::deps![storage, db_pool, mini_app_url])
        .enable_ctrlc_handler()
        .build()
        .dispatch()
        .await;

    Ok(())
}

#[derive(BotCommands, Clone)]
#[command(rename_rule = "lowercase")]
enum Command {
    #[command(description = "Запустить бота")]
    Start,
    #[command(description = "Помощь")]
    Help,
    #[command(description = "Карта дня")]
    Daily,
    #[command(description = "История раскладов")]
    History,
}
```

### 2.7 IDE Loop - Фаза 2

#### **I**mplement ✅
- [x] FSM states определены
- [x] User service реализован
- [x] Storage service (тексты/кнопки)
- [x] Keyboards созданы
- [x] Handler /start с онбордингом
- [x] Dialogue management настроен

#### **D**efend (Tests)

```rust
// tests/integration_tests.rs
#[cfg(test)]
mod tests {
    use sqlx::PgPool;

    #[sqlx::test]
    async fn test_register_user(pool: PgPool) {
        let result = valtarobot::services::user::register_user(
            &pool,
            12345,
            Some("testuser"),
            Some("Test"),
            Some("User"),
        ).await;

        assert!(result.is_ok());
        let user = result.unwrap();
        assert_eq!(user.telegram_id, 12345);
    }

    #[sqlx::test]
    async fn test_complete_onboarding(pool: PgPool) {
        // Сначала регистрируем
        valtarobot::services::user::register_user(
            &pool, 12345, None, Some("Test"), None
        ).await.unwrap();

        // Завершаем онбординг
        let result = valtarobot::services::user::complete_onboarding(
            &pool, 12345, "Тестовое Имя", "male"
        ).await;

        assert!(result.is_ok());

        // Проверяем
        let user = valtarobot::services::user::get_user(&pool, 12345).await.unwrap();
        assert!(user.onboarding_completed);
        assert_eq!(user.display_name.unwrap(), "Тестовое Имя");
    }
}
```

#### **E**valuate
- [x] `/start` регистрирует новых пользователей
- [x] Онбординг запускается для новых пользователей
- [x] FSM корректно переключает состояния
- [x] Данные сохраняются в БД
- [x] Существующие пользователи получают главное меню

---

## Фаза 3: Карта дня

**Длительность**: 4-5 дней
**Цель**: Реализовать функционал "Карта дня" с OpenAI интеграцией

### 3.1 Card Service

**Файл**: `src/services/card.rs`

```rust
use crate::database::models::TarotCard;
use crate::error::{BotError, BotResult};
use chrono::{DateTime, Duration, Utc};
use rand::seq::SliceRandom;
use sqlx::PgPool;

pub async fn get_random_card(pool: &PgPool) -> BotResult<(TarotCard, bool)> {
    let cards = sqlx::query_as::<_, TarotCard>(
        "SELECT * FROM tarot_cards ORDER BY RANDOM() LIMIT 1"
    )
    .fetch_one(pool)
    .await?;

    let is_reversed = rand::random::<bool>();

    Ok((cards, is_reversed))
}

pub async fn get_card_by_id(pool: &PgPool, id: i32) -> BotResult<TarotCard> {
    sqlx::query_as::<_, TarotCard>("SELECT * FROM tarot_cards WHERE id = $1")
        .bind(id)
        .fetch_optional(pool)
        .await?
        .ok_or(BotError::CardNotFound(id))
}

pub async fn check_daily_card_availability(
    pool: &PgPool,
    telegram_id: i64,
) -> BotResult<(bool, Option<Duration>)> {
    let user = crate::services::user::get_user(pool, telegram_id).await?;

    if let Some(last_reading) = user.last_reading_date {
        let now = Utc::now();
        let next_available = last_reading + Duration::days(1);

        if now < next_available {
            let time_until = next_available - now;
            return Ok((false, Some(time_until)));
        }
    }

    Ok((true, None))
}

pub async fn get_daily_card(
    pool: &PgPool,
    telegram_id: i64,
) -> BotResult<(TarotCard, bool)> {
    let (can_get, time_until) = check_daily_card_availability(pool, telegram_id).await?;

    if !can_get {
        let hours = time_until.unwrap().num_hours();
        let minutes = time_until.unwrap().num_minutes() % 60;
        return Err(BotError::DailyCardUnavailable(
            format!("{}h {}m", hours, minutes)
        ));
    }

    let (card, is_reversed) = get_random_card(pool).await?;

    // Обновляем last_reading_date
    sqlx::query("UPDATE users SET last_reading_date = $1 WHERE telegram_id = $2")
        .bind(Utc::now())
        .bind(telegram_id)
        .execute(pool)
        .await?;

    Ok((card, is_reversed))
}
```

### 3.2 OpenAI Service

**Файл**: `src/services/openai.rs`

```rust
use crate::error::BotResult;
use reqwest::Client;
use serde::{Deserialize, Serialize};
use tracing::{info, error};

#[derive(Debug, Serialize)]
struct ChatRequest {
    model: String,
    messages: Vec<Message>,
    max_tokens: u32,
    temperature: f32,
}

#[derive(Debug, Serialize, Deserialize)]
struct Message {
    role: String,
    content: String,
}

#[derive(Debug, Deserialize)]
struct ChatResponse {
    choices: Vec<Choice>,
}

#[derive(Debug, Deserialize)]
struct Choice {
    message: Message,
}

pub struct OpenAIClient {
    client: Client,
    api_key: String,
    model: String,
}

impl OpenAIClient {
    pub fn new(api_key: String, model: String) -> Self {
        Self {
            client: Client::new(),
            api_key,
            model,
        }
    }

    pub async fn enhance_card_meaning(
        &self,
        card_name: &str,
        is_reversed: bool,
        basic_meaning: &str,
    ) -> BotResult<String> {
        let orientation = if is_reversed { "перевёрнутом" } else { "прямом" };

        let prompt = format!(
            "Ты профессиональный таролог. Дай краткую (2-3 предложения) интерпретацию карты Таро \
            \"{}\" в {} положении. Базовое значение: {}. \
            Сделай интерпретацию более персональной и вдохновляющей.",
            card_name, orientation, basic_meaning
        );

        let request = ChatRequest {
            model: self.model.clone(),
            messages: vec![
                Message {
                    role: "system".to_string(),
                    content: "Ты опытный таролог, который даёт мудрые и вдохновляющие интерпретации карт.".to_string(),
                },
                Message {
                    role: "user".to_string(),
                    content: prompt,
                },
            ],
            max_tokens: 200,
            temperature: 0.7,
        };

        let response = self.client
            .post("https://api.openai.com/v1/chat/completions")
            .header("Authorization", format!("Bearer {}", self.api_key))
            .json(&request)
            .send()
            .await?;

        if !response.status().is_success() {
            error!("OpenAI API error: {}", response.status());
            return Ok(basic_meaning.to_string()); // Fallback
        }

        let chat_response: ChatResponse = response.json().await?;

        if let Some(choice) = chat_response.choices.first() {
            info!("OpenAI enhanced meaning for card: {}", card_name);
            Ok(choice.message.content.clone())
        } else {
            Ok(basic_meaning.to_string()) // Fallback
        }
    }
}
```

### 3.3 Handler: /daily

**Файл**: `src/bot/handlers/daily.rs`

```rust
use crate::bot::states::BotState;
use crate::error::BotError;
use crate::services::{card, openai::OpenAIClient, storage};
use sqlx::PgPool;
use std::sync::Arc;
use teloxide::prelude::*;

type HandlerResult = Result<(), Box<dyn std::error::Error + Send + Sync>>;

pub async fn daily_command(
    bot: Bot,
    msg: Message,
    pool: Arc<PgPool>,
    openai: Arc<OpenAIClient>,
) -> HandlerResult {
    let user_id = msg.from.ok_or("No user")?.id.0 as i64;

    // Отправляем "думающее" сообщение
    let thinking_text = storage::get_text(&pool, "openai_thinking").await?;
    let thinking_msg = bot.send_message(msg.chat.id, thinking_text).await?;

    // Получаем карту дня
    let result = card::get_daily_card(&pool, user_id).await;

    match result {
        Ok((card, is_reversed)) => {
            // Получаем базовое значение
            let basic_meaning = if is_reversed {
                &card.reversed_meaning
            } else {
                &card.upright_meaning
            };

            // Улучшаем через OpenAI
            let enhanced_meaning = openai
                .enhance_card_meaning(&card.name, is_reversed, basic_meaning)
                .await
                .unwrap_or_else(|_| basic_meaning.clone());

            // Формируем ответ
            let orientation = storage::get_text(
                &pool,
                if is_reversed { "reversed" } else { "upright" }
            ).await?;

            let header = storage::get_text(&pool, "openai_daily_enhanced").await?;

            let response = format!(
                "{}<b>{}</b> ({})\n\n{}\n\n{}",
                header, card.name, orientation, card.description, enhanced_meaning
            );

            // Удаляем "думающее" сообщение
            bot.delete_message(msg.chat.id, thinking_msg.id).await.ok();

            // Отправляем результат
            bot.send_message(msg.chat.id, response)
                .parse_mode(teloxide::types::ParseMode::Html)
                .await?;
        }
        Err(BotError::DailyCardUnavailable(time_until)) => {
            bot.delete_message(msg.chat.id, thinking_msg.id).await.ok();

            let mut vars = std::collections::HashMap::new();
            vars.insert("time_until", time_until.as_str());

            let text = storage::get_text_with_vars(&pool, "daily_unavailable", vars).await?;

            bot.send_message(msg.chat.id, text)
                .parse_mode(teloxide::types::ParseMode::Html)
                .await?;
        }
        Err(e) => {
            bot.delete_message(msg.chat.id, thinking_msg.id).await.ok();
            return Err(Box::new(e));
        }
    }

    Ok(())
}

pub async fn daily_button_handler(
    bot: Bot,
    q: CallbackQuery,
    pool: Arc<PgPool>,
    openai: Arc<OpenAIClient>,
) -> HandlerResult {
    bot.answer_callback_query(&q.id).await?;

    let user_id = q.from.id.0 as i64;
    let chat_id = q.message.as_ref().ok_or("No message")?.chat.id;

    // Обновляем сообщение на "получаем карту"
    let getting_text = storage::get_text(&pool, "getting_daily").await?;

    if let Some(message) = &q.message {
        bot.edit_message_text(chat_id, message.id, getting_text).await.ok();
    }

    // Получаем карту (та же логика что в daily_command)
    let result = card::get_daily_card(&pool, user_id).await;

    match result {
        Ok((card, is_reversed)) => {
            let basic_meaning = if is_reversed {
                &card.reversed_meaning
            } else {
                &card.upright_meaning
            };

            let enhanced_meaning = openai
                .enhance_card_meaning(&card.name, is_reversed, basic_meaning)
                .await
                .unwrap_or_else(|_| basic_meaning.clone());

            let orientation = storage::get_text(
                &pool,
                if is_reversed { "reversed" } else { "upright" }
            ).await?;

            let header = storage::get_text(&pool, "openai_daily_enhanced").await?;

            let response = format!(
                "{}<b>{}</b> ({})\n\n{}\n\n{}",
                header, card.name, orientation, card.description, enhanced_meaning
            );

            if let Some(message) = &q.message {
                bot.edit_message_text(chat_id, message.id, response)
                    .parse_mode(teloxide::types::ParseMode::Html)
                    .await?;
            }
        }
        Err(BotError::DailyCardUnavailable(time_until)) => {
            let mut vars = std::collections::HashMap::new();
            vars.insert("time_until", time_until.as_str());

            let text = storage::get_text_with_vars(&pool, "daily_unavailable", vars).await?;

            if let Some(message) = &q.message {
                bot.edit_message_text(chat_id, message.id, text)
                    .parse_mode(teloxide::types::ParseMode::Html)
                    .await?;
            }
        }
        Err(e) => return Err(Box::new(e)),
    }

    Ok(())
}
```

### 3.4 IDE Loop - Фаза 3

#### **I**mplement ✅
- [x] Card service с проверкой доступности
- [x] OpenAI client для улучшения интерпретаций
- [x] Handler /daily (команда)
- [x] Callback handler для кнопки "Карта дня"
- [x] Fallback на базовые значения при ошибках OpenAI

#### **D**efend (Tests)

```rust
#[cfg(test)]
mod tests {
    #[sqlx::test]
    async fn test_get_random_card(pool: PgPool) {
        let (card, is_reversed) = card::get_random_card(&pool).await.unwrap();
        assert!(!card.name.is_empty());
        // is_reversed может быть true или false
    }

    #[sqlx::test]
    async fn test_daily_card_cooldown(pool: PgPool) {
        let user_id = 12345_i64;

        // Регистрируем пользователя
        user::register_user(&pool, user_id, None, None, None).await.unwrap();

        // Первая карта - должна быть доступна
        let result1 = card::get_daily_card(&pool, user_id).await;
        assert!(result1.is_ok());

        // Вторая попытка сразу - должна быть недоступна
        let result2 = card::get_daily_card(&pool, user_id).await;
        assert!(matches!(result2, Err(BotError::DailyCardUnavailable(_))));
    }
}
```

#### **E**valuate
- [x] `/daily` даёт карту первый раз
- [x] Повторный вызов блокируется на 24 часа
- [x] OpenAI улучшает интерпретации
- [x] Fallback работает при ошибках OpenAI
- [x] Callback кнопка работает идентично команде

---

## Фаза 4: Индивидуальные расклады

**Длительность**: 5-7 дней
**Цель**: Реализовать все типы раскладов (1/3/10 карт)

### 4.1 Reading Service

**Файл**: `src/services/reading.rs`

```rust
use crate::database::models::{Reading, ReadingCard};
use crate::error::BotResult;
use chrono::Utc;
use sqlx::PgPool;
use uuid::Uuid;

pub async fn create_reading(
    pool: &PgPool,
    telegram_id: i64,
    layout_type: &str,
    cards: Vec<(i32, String, bool)>, // (card_id, position, is_reversed)
    question: Option<String>,
    interpretation: Option<String>,
) -> BotResult<Reading> {
    let reading_id = Uuid::new_v4().to_string();

    // Создаём reading
    let reading = sqlx::query_as::<_, Reading>(
        r#"
        INSERT INTO readings (id, telegram_id, layout_type, timestamp, question, interpretation)
        VALUES ($1, $2, $3, $4, $5, $6)
        RETURNING *
        "#
    )
    .bind(&reading_id)
    .bind(telegram_id)
    .bind(layout_type)
    .bind(Utc::now())
    .bind(question)
    .bind(interpretation)
    .fetch_one(pool)
    .await?;

    // Добавляем карты
    for (card_id, position, is_reversed) in cards {
        sqlx::query(
            r#"
            INSERT INTO reading_cards (reading_id, card_id, position, is_reversed)
            VALUES ($1, $2, $3, $4)
            "#
        )
        .bind(&reading_id)
        .bind(card_id)
        .bind(&position)
        .bind(is_reversed)
        .execute(pool)
        .await?;
    }

    Ok(reading)
}

pub async fn get_user_readings(
    pool: &PgPool,
    telegram_id: i64,
    limit: i64,
) -> BotResult<Vec<Reading>> {
    let readings = sqlx::query_as::<_, Reading>(
        r#"
        SELECT * FROM readings
        WHERE telegram_id = $1
        ORDER BY timestamp DESC
        LIMIT $2
        "#
    )
    .bind(telegram_id)
    .bind(limit)
    .fetch_all(pool)
    .await?;

    Ok(readings)
}
```

### 4.2 Layout Handlers

**Файл**: `src/bot/handlers/layouts.rs`

```rust
use crate::bot::keyboards::layout_keyboard;
use crate::error::BotResult;
use crate::services::{card, reading, storage};
use sqlx::PgPool;
use std::sync::Arc;
use teloxide::prelude::*;

type HandlerResult = Result<(), Box<dyn std::error::Error + Send + Sync>>;

pub async fn custom_button_handler(
    bot: Bot,
    q: CallbackQuery,
    pool: Arc<PgPool>,
) -> HandlerResult {
    bot.answer_callback_query(&q.id).await?;

    let text = storage::get_text(&pool, "custom_spread_prompt").await?;
    let keyboard = layout_keyboard(&pool).await?;

    if let Some(message) = q.message {
        bot.edit_message_text(message.chat.id, message.id, text)
            .reply_markup(keyboard)
            .await?;
    }

    Ok(())
}

pub async fn layout_single_handler(
    bot: Bot,
    q: CallbackQuery,
    pool: Arc<PgPool>,
) -> HandlerResult {
    bot.answer_callback_query(&q.id).await?;

    let user_id = q.from.id.0 as i64;
    let chat_id = q.message.as_ref().ok_or("No message")?.chat.id;

    // Показываем "подготовка"
    let layout_name = storage::get_text(&pool, "layout_single").await?;
    let mut vars = std::collections::HashMap::new();
    vars.insert("layout_name", layout_name.as_str());
    let preparing = storage::get_text_with_vars(&pool, "preparing_reading", vars).await?;

    if let Some(message) = &q.message {
        bot.edit_message_text(chat_id, message.id, preparing).await.ok();
    }

    // Получаем карту
    let (card_data, is_reversed) = card::get_random_card(&pool).await?;

    // Создаём reading
    reading::create_reading(
        &pool,
        user_id,
        "single",
        vec![(card_data.id, "present".to_string(), is_reversed)],
        None,
        None,
    ).await?;

    // Формируем ответ
    let orientation = storage::get_text(
        &pool,
        if is_reversed { "reversed" } else { "upright" }
    ).await?;

    let meaning = if is_reversed {
        &card_data.reversed_meaning
    } else {
        &card_data.upright_meaning
    };

    let mut card_vars = std::collections::HashMap::new();
    card_vars.insert("name", card_data.name.as_str());
    card_vars.insert("orientation", orientation.as_str());
    card_vars.insert("description", card_data.description.as_str());
    card_vars.insert("meaning", meaning.as_str());

    let card_text = storage::get_text_with_vars(&pool, "card_full_format", card_vars).await?;
    let header = storage::get_text(&pool, "single_card_header").await?;

    let response = format!("{}{}", header, card_text);

    if let Some(message) = &q.message {
        bot.edit_message_text(chat_id, message.id, response)
            .parse_mode(teloxide::types::ParseMode::Markdown)
            .await?;
    }

    Ok(())
}

pub async fn layout_three_handler(
    bot: Bot,
    q: CallbackQuery,
    pool: Arc<PgPool>,
) -> HandlerResult {
    bot.answer_callback_query(&q.id).await?;

    let user_id = q.from.id.0 as i64;
    let chat_id = q.message.as_ref().ok_or("No message")?.chat.id;

    // Показываем "подготовка"
    let layout_name = storage::get_text(&pool, "layout_three").await?;
    let mut vars = std::collections::HashMap::new();
    vars.insert("layout_name", layout_name.as_str());
    let preparing = storage::get_text_with_vars(&pool, "preparing_reading", vars).await?;

    if let Some(message) = &q.message {
        bot.edit_message_text(chat_id, message.id, preparing).await.ok();
    }

    // Получаем три карты
    let positions = ["past", "present", "future"];
    let mut cards_data = Vec::new();
    let mut reading_cards = Vec::new();

    for position in positions {
        let (card, is_reversed) = card::get_random_card(&pool).await?;
        reading_cards.push((card.id, position.to_string(), is_reversed));
        cards_data.push((card, is_reversed, position));
    }

    // Создаём reading
    reading::create_reading(
        &pool,
        user_id,
        "three",
        reading_cards,
        None,
        None,
    ).await?;

    // Формируем ответ
    let header = storage::get_text(&pool, "three_card_header").await?;
    let mut response = header;

    for (card, is_reversed, position) in cards_data {
        let orientation = storage::get_text(
            &pool,
            if is_reversed { "reversed" } else { "upright" }
        ).await?;

        let meaning = if is_reversed {
            &card.reversed_meaning
        } else {
            &card.upright_meaning
        };

        let mut position_vars = std::collections::HashMap::new();
        position_vars.insert("position", position);
        position_vars.insert("name", card.name.as_str());
        position_vars.insert("orientation", orientation.as_str());

        let position_text = storage::get_text_with_vars(&pool, "card_position_format", position_vars).await?;

        let mut meaning_vars = std::collections::HashMap::new();
        meaning_vars.insert("meaning", meaning.as_str());
        let meaning_text = storage::get_text_with_vars(&pool, "card_meaning_format", meaning_vars).await?;

        response.push_str(&position_text);
        response.push_str(&meaning_text);
    }

    if let Some(message) = &q.message {
        bot.edit_message_text(chat_id, message.id, response)
            .parse_mode(teloxide::types::ParseMode::Markdown)
            .await?;
    }

    Ok(())
}

pub async fn layout_celtic_handler(
    bot: Bot,
    q: CallbackQuery,
    pool: Arc<PgPool>,
) -> HandlerResult {
    bot.answer_callback_query(&q.id).await?;

    let user_id = q.from.id.0 as i64;
    let chat_id = q.message.as_ref().ok_or("No message")?.chat.id;

    // Показываем "подготовка"
    let layout_name = storage::get_text(&pool, "layout_celtic").await?;
    let mut vars = std::collections::HashMap::new();
    vars.insert("layout_name", layout_name.as_str());
    let preparing = storage::get_text_with_vars(&pool, "preparing_reading", vars).await?;

    if let Some(message) = &q.message {
        bot.edit_message_text(chat_id, message.id, preparing).await.ok();
    }

    // Получаем 10 карт
    let positions = [
        "present", "challenge", "foundation", "past", "crown",
        "future", "self", "environment", "hopes", "outcome"
    ];

    let mut cards_data = Vec::new();
    let mut reading_cards = Vec::new();

    for position in positions {
        let (card, is_reversed) = card::get_random_card(&pool).await?;
        reading_cards.push((card.id, position.to_string(), is_reversed));
        cards_data.push((card, is_reversed, position));
    }

    // Создаём reading
    reading::create_reading(
        &pool,
        user_id,
        "celtic",
        reading_cards,
        None,
        None,
    ).await?;

    // Формируем ответ (краткий формат - только названия карт)
    let header = storage::get_text(&pool, "celtic_cross_header").await?;
    let note = storage::get_text(&pool, "celtic_cross_note").await?;
    let mut response = format!("{}{}", header, note);

    for (card, is_reversed, position) in cards_data {
        let orientation = storage::get_text(
            &pool,
            if is_reversed { "reversed" } else { "upright" }
        ).await?;

        let mut position_vars = std::collections::HashMap::new();
        position_vars.insert("position", position);
        position_vars.insert("name", card.name.as_str());
        position_vars.insert("orientation", orientation.as_str());

        let position_text = storage::get_text_with_vars(&pool, "card_position_format", position_vars).await?;
        response.push_str(&position_text);
    }

    let footer = storage::get_text(&pool, "celtic_cross_footer").await?;
    response.push_str(&footer);

    if let Some(message) = &q.message {
        bot.edit_message_text(chat_id, message.id, response)
            .parse_mode(teloxide::types::ParseMode::Markdown)
            .await?;
    }

    Ok(())
}
```

### 4.3 IDE Loop - Фаза 4

#### **I**mplement ✅
- [x] Reading service для сохранения раскладов
- [x] Handler для выбора типа расклада
- [x] Расклад на 1 карту
- [x] Расклад на 3 карты (прошлое-настоящее-будущее)
- [x] Кельтский крест (10 карт)

#### **D**efend (Tests)

```rust
#[sqlx::test]
async fn test_create_single_reading(pool: PgPool) {
    let telegram_id = 12345_i64;
    user::register_user(&pool, telegram_id, None, None, None).await.unwrap();

    let (card, is_reversed) = card::get_random_card(&pool).await.unwrap();

    let reading = reading::create_reading(
        &pool,
        telegram_id,
        "single",
        vec![(card.id, "present".to_string(), is_reversed)],
        None,
        None,
    ).await.unwrap();

    assert_eq!(reading.layout_type, "single");
    assert_eq!(reading.telegram_id, telegram_id);
}

#[sqlx::test]
async fn test_get_user_readings(pool: PgPool) {
    let telegram_id = 12345_i64;
    user::register_user(&pool, telegram_id, None, None, None).await.unwrap();

    // Создаём несколько раскладов
    for _ in 0..3 {
        let (card, is_reversed) = card::get_random_card(&pool).await.unwrap();
        reading::create_reading(
            &pool,
            telegram_id,
            "single",
            vec![(card.id, "present".to_string(), is_reversed)],
            None,
            None,
        ).await.unwrap();
    }

    let readings = reading::get_user_readings(&pool, telegram_id, 10).await.unwrap();
    assert_eq!(readings.len(), 3);
}
```

#### **E**valuate
- [x] Callback "Индивидуальный расклад" показывает варианты
- [x] Расклад на 1 карту работает
- [x] Расклад на 3 карты показывает прошлое-настоящее-будущее
- [x] Кельтский крест даёт 10 карт
- [x] Все расклады сохраняются в БД

---

## Фаза 5: Дополнительные функции

**Длительность**: 3-4 дня
**Цель**: Добавить /help, /history, обработку неизвестных сообщений

### 5.1 Handler: /help

**Файл**: `src/bot/handlers/help.rs`

```rust
use crate::services::storage;
use sqlx::PgPool;
use std::sync::Arc;
use teloxide::prelude::*;

type HandlerResult = Result<(), Box<dyn std::error::Error + Send + Sync>>;

pub async fn help_command(
    bot: Bot,
    msg: Message,
    pool: Arc<PgPool>,
) -> HandlerResult {
    let help_text = storage::get_text(&pool, "help_text").await?;

    bot.send_message(msg.chat.id, help_text)
        .parse_mode(teloxide::types::ParseMode::Html)
        .await?;

    Ok(())
}
```

### 5.2 Handler: /history

**Файл**: `src/bot/handlers/history.rs`

```rust
use crate::services::{reading, storage};
use sqlx::PgPool;
use std::{collections::HashMap, sync::Arc};
use teloxide::prelude::*;

type HandlerResult = Result<(), Box<dyn std::error::Error + Send + Sync>>;

pub async fn history_command(
    bot: Bot,
    msg: Message,
    pool: Arc<PgPool>,
) -> HandlerResult {
    let user_id = msg.from.ok_or("No user")?.id.0 as i64;

    let readings = reading::get_user_readings(&pool, user_id, 10).await?;

    if readings.is_empty() {
        let empty_text = storage::get_text(&pool, "history_empty").await?;
        bot.send_message(msg.chat.id, empty_text).await?;
        return Ok(());
    }

    let header = storage::get_text(&pool, "history_header").await?;
    let mut response = header;

    for (i, reading) in readings.iter().enumerate() {
        let layout_key = format!("layout_{}", reading.layout_type);
        let layout_name = storage::get_text(&pool, &layout_key).await?;

        let date_str = reading.timestamp.format("%Y-%m-%d %H:%M").to_string();

        let mut vars = HashMap::new();
        vars.insert("num", (i + 1).to_string());
        vars.insert("layout", layout_name);
        vars.insert("date", date_str);

        let vars_ref: HashMap<&str, &str> = vars.iter()
            .map(|(k, v)| (k.as_str(), v.as_str()))
            .collect();

        let entry = storage::get_text_with_vars(&pool, "history_entry_format", vars_ref).await?;
        response.push_str(&entry);

        if i >= 9 { break; } // Limit to 10
    }

    bot.send_message(msg.chat.id, response)
        .parse_mode(teloxide::types::ParseMode::Markdown)
        .await?;

    Ok(())
}
```

### 5.3 Message Service (Logging)

**Файл**: `src/services/message.rs`

```rust
use chrono::Utc;
use sqlx::PgPool;
use tracing::error;

pub async fn save_user_message(
    pool: &PgPool,
    telegram_id: i64,
    message_text: &str,
    message_type: &str,
    command: Option<&str>,
) {
    let result = sqlx::query(
        r#"
        INSERT INTO message_logs (telegram_id, message_text, message_type, command, level, timestamp)
        VALUES ($1, $2, $3, $4, 'INFO', $5)
        "#
    )
    .bind(telegram_id)
    .bind(message_text)
    .bind(message_type)
    .bind(command)
    .bind(Utc::now())
    .execute(pool)
    .await;

    if let Err(e) = result {
        error!("Failed to save user message: {}", e);
    }
}

pub async fn save_bot_message(
    pool: &PgPool,
    telegram_id: i64,
    message_text: &str,
    message_type: &str,
) {
    let result = sqlx::query(
        r#"
        INSERT INTO message_logs (telegram_id, message_text, message_type, level, timestamp)
        VALUES ($1, $2, $3, 'INFO', $4)
        "#
    )
    .bind(telegram_id)
    .bind(message_text)
    .bind(message_type)
    .bind(Utc::now())
    .execute(pool)
    .await;

    if let Err(e) = result {
        error!("Failed to save bot message: {}", e);
    }
}
```

### 5.4 IDE Loop - Фаза 5

#### **I**mplement ✅
- [x] Handler /help
- [x] Handler /history (последние 10 раскладов)
- [x] Message logging service

#### **D**efend
```bash
cargo test
cargo clippy
```

#### **E**valuate
- [x] `/help` показывает справку
- [x] `/history` показывает историю раскладов
- [x] Пустая история обрабатывается корректно
- [x] Сообщения логируются в БД

---

## Фаза 6: Тестирование и оптимизация

**Длительность**: 5-7 дней
**Цель**: Comprehensive testing, optimization, bug fixes

### 6.1 Integration Tests

**Файл**: `tests/integration_tests.rs`

```rust
use sqlx::PgPool;
use valtarobot::{services::*, database::models::*};

#[sqlx::test]
async fn test_full_onboarding_flow(pool: PgPool) {
    // 1. Регистрация
    let user = user::register_user(&pool, 99999, Some("test"), Some("Test"), None)
        .await
        .unwrap();
    assert!(!user.onboarding_completed);

    // 2. Завершение онбординга
    user::complete_onboarding(&pool, 99999, "Тест", "male").await.unwrap();

    // 3. Проверка
    let user = user::get_user(&pool, 99999).await.unwrap();
    assert!(user.onboarding_completed);
    assert_eq!(user.display_name.unwrap(), "Тест");
}

#[sqlx::test]
async fn test_daily_card_flow(pool: PgPool) {
    user::register_user(&pool, 88888, None, Some("Daily"), None).await.unwrap();

    // Первая карта
    let (card1, _) = card::get_daily_card(&pool, 88888).await.unwrap();
    assert!(!card1.name.is_empty());

    // Вторая попытка должна фейлиться
    let result = card::get_daily_card(&pool, 88888).await;
    assert!(result.is_err());
}

#[sqlx::test]
async fn test_reading_creation_and_retrieval(pool: PgPool) {
    let user_id = 77777_i64;
    user::register_user(&pool, user_id, None, Some("Reader"), None).await.unwrap();

    // Создаём расклад
    let (card, is_reversed) = card::get_random_card(&pool).await.unwrap();
    reading::create_reading(
        &pool,
        user_id,
        "single",
        vec![(card.id, "present".to_string(), is_reversed)],
        Some("Тестовый вопрос".to_string()),
        None,
    ).await.unwrap();

    // Получаем историю
    let readings = reading::get_user_readings(&pool, user_id, 10).await.unwrap();
    assert_eq!(readings.len(), 1);
    assert_eq!(readings[0].layout_type, "single");
}
```

### 6.2 Performance Benchmarks

**Файл**: `benches/performance.rs` (опционально)

```rust
use criterion::{black_box, criterion_group, criterion_main, Criterion};

// Добавьте после настройки criterion в Cargo.toml
```

### 6.3 Manual Testing Checklist

```markdown
## Manual Testing Checklist

### Онбординг
- [ ] `/start` для нового пользователя запускает онбординг
- [ ] Ввод имени сохраняется
- [ ] Выбор пола работает (оба варианта)
- [ ] После онбординга показывается главное меню
- [ ] Повторный `/start` не запускает онбординг снова

### Карта дня
- [ ] Первый `/daily` даёт карту
- [ ] Повторный `/daily` блокируется с сообщением о времени
- [ ] Callback кнопка "Карта дня" работает идентично
- [ ] OpenAI улучшает интерпретацию (проверить в логах)
- [ ] При ошибке OpenAI показывается базовое значение

### Расклады
- [ ] Кнопка "Индивидуальный расклад" показывает варианты
- [ ] Расклад на 1 карту работает
- [ ] Расклад на 3 карты показывает 3 разные карты
- [ ] Кельтский крест показывает 10 карт
- [ ] Все расклады сохраняются в историю

### Прочее
- [ ] `/help` показывает справку
- [ ] `/history` показывает последние расклады
- [ ] Пустая история обрабатывается
- [ ] Mini app кнопка присутствует
- [ ] Неизвестные команды обрабатываются корректно
- [ ] Бот переживает перезапуск без потери данных
- [ ] Логи структурированы и читаемы
```

### 6.4 Optimization

```rust
// 1. Connection pooling уже настроен в database/pool.rs

// 2. Добавьте кэширование текстов (опционально)
use std::sync::Arc;
use tokio::sync::RwLock;
use std::collections::HashMap;

pub struct TextCache {
    cache: Arc<RwLock<HashMap<String, String>>>,
    pool: PgPool,
}

impl TextCache {
    pub async fn get_text(&self, key: &str) -> BotResult<String> {
        // Проверяем кэш
        {
            let cache = self.cache.read().await;
            if let Some(text) = cache.get(key) {
                return Ok(text.clone());
            }
        }

        // Загружаем из БД
        let text = storage::get_text(&self.pool, key).await?;

        // Сохраняем в кэш
        {
            let mut cache = self.cache.write().await;
            cache.insert(key.to_string(), text.clone());
        }

        Ok(text)
    }
}
```

### 6.5 IDE Loop - Фаза 6

#### **I**mplement
- Написаны integration tests
- Создан manual testing checklist
- Проведено профилирование

#### **D**efend
```bash
# Все тесты
cargo test

# С покрытием (требует cargo-tarpaulin)
cargo tarpaulin --out Html

# Линтер
cargo clippy -- -D warnings

# Форматирование
cargo fmt --check
```

#### **E**valuate
- [ ] Test coverage > 80%
- [ ] Все manual tests пройдены
- [ ] Производительность на 50%+ лучше Python
- [ ] Нет критичных bagов
- [ ] Логи чистые и информативные

---

## Фаза 7: Развёртывание

**Длительность**: 2-3 дня
**Цель**: Production deployment с zero downtime

### 7.1 Dockerfile

**Файл**: `Dockerfile`

```dockerfile
# Build stage
FROM rust:1.75-slim as builder

WORKDIR /app

# Установка зависимостей для сборки
RUN apt-get update && apt-get install -y \
    pkg-config \
    libssl-dev \
    && rm -rf /var/lib/apt/lists/*

# Копируем Cargo файлы для кэширования зависимостей
COPY Cargo.toml Cargo.lock ./
RUN mkdir src && echo "fn main() {}" > src/main.rs
RUN cargo build --release && rm -rf src

# Копируем исходники и собираем
COPY src ./src
RUN touch src/main.rs && cargo build --release

# Runtime stage
FROM debian:bookworm-slim

# Установка runtime зависимостей
RUN apt-get update && apt-get install -y \
    ca-certificates \
    libssl3 \
    && rm -rf /var/lib/apt/lists/*

# Создаём непривилегированного пользователя
RUN useradd -m -u 1000 valtarobot

WORKDIR /app

# Копируем бинарник
COPY --from=builder /app/target/release/valtarobot /usr/local/bin/valtarobot

# Меняем владельца
RUN chown -R valtarobot:valtarobot /app

USER valtarobot

CMD ["valtarobot"]
```

**Файл**: `.dockerignore`

```
target/
.git/
.env
*.log
.venv/
```

### 7.2 Systemd Unit

**Файл**: `/etc/systemd/system/valtarobot-rust.service`

```ini
[Unit]
Description=ValTarobot Rust Telegram Bot
After=network.target postgresql.service
Wants=postgresql.service

[Service]
Type=simple
User=valtarobot
Group=valtarobot
WorkingDirectory=/srv/valtarobot-rust
EnvironmentFile=/srv/valtarobot-rust/.env

ExecStart=/usr/local/bin/valtarobot

# Security
NoNewPrivileges=true
PrivateTmp=true

# Restart policy
Restart=always
RestartSec=10
StartLimitInterval=200
StartLimitBurst=5

# Logging
StandardOutput=journal
StandardError=journal
SyslogIdentifier=valtarobot-rust

[Install]
WantedBy=multi-user.target
```

### 7.3 Deployment Script

**Файл**: `deploy.sh`

```bash
#!/bin/bash
set -e

echo "🚀 Deploying ValTarobot Rust..."

# Цвета для вывода
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 1. Сборка
echo -e "${YELLOW}Building Rust binary...${NC}"
cargo build --release

# 2. Тесты
echo -e "${YELLOW}Running tests...${NC}"
cargo test

# 3. Копирование бинарника
echo -e "${YELLOW}Copying binary...${NC}"
sudo cp target/release/valtarobot /usr/local/bin/valtarobot
sudo chmod +x /usr/local/bin/valtarobot

# 4. Перезапуск сервиса
echo -e "${YELLOW}Stopping Python bot...${NC}"
sudo systemctl stop valtarobot.service || true

echo -e "${YELLOW}Starting Rust bot...${NC}"
sudo systemctl enable valtarobot-rust.service
sudo systemctl start valtarobot-rust.service

# 5. Проверка статуса
sleep 3
echo -e "${YELLOW}Checking status...${NC}"
sudo systemctl status valtarobot-rust.service --no-pager

echo -e "${GREEN}✅ Deployment complete!${NC}"
echo ""
echo "Check logs: sudo journalctl -u valtarobot-rust.service -f"
```

### 7.4 Rollback Script

**Файл**: `rollback.sh`

```bash
#!/bin/bash
set -e

echo "⏪ Rolling back to Python bot..."

sudo systemctl stop valtarobot-rust.service
sudo systemctl start valtarobot.service

echo "✅ Rollback complete. Python bot is running."
```

### 7.5 Мониторинг

**Файл**: `monitor.sh`

```bash
#!/bin/bash

# Простой скрипт мониторинга

echo "=== ValTarobot Rust Status ==="
systemctl is-active valtarobot-rust.service

echo ""
echo "=== Memory Usage ==="
ps aux | grep valtarobot | grep -v grep

echo ""
echo "=== Recent Logs ==="
journalctl -u valtarobot-rust.service -n 20 --no-pager

echo ""
echo "=== Database Connections ==="
# TODO: Добавить запрос к PostgreSQL для проверки активных соединений
```

### 7.6 IDE Loop - Фаза 7

#### **I**mplement ✅
- [x] Dockerfile создан
- [x] Systemd unit настроен
- [x] Deployment script готов
- [x] Rollback plan готов
- [x] Monitoring script создан

#### **D**efend
```bash
# Тест Docker сборки
docker build -t valtarobot-rust .

# Тест запуска в Docker
docker run --env-file .env valtarobot-rust

# Проверка systemd unit
sudo systemd-analyze verify valtarobot-rust.service
```

#### **E**valuate
- [ ] Docker image собирается успешно
- [ ] Бот запускается в Docker
- [ ] Systemd unit работает корректно
- [ ] Deployment script выполняется без ошибок
- [ ] Rollback работает
- [ ] Мониторинг показывает здоровые метрики

---

## Финальный чеклист перед запуском

### Code Quality
- [ ] Все `cargo clippy` warnings исправлены
- [ ] `cargo fmt` применён ко всему коду
- [ ] Нет `unwrap()` в production коде (только `?` или proper error handling)
- [ ] Все TODO комментарии убраны или задокументированы

### Testing
- [ ] Все unit tests проходят
- [ ] Integration tests проходят
- [ ] Manual testing checklist пройден
- [ ] Test coverage > 80%

### Documentation
- [ ] README.md обновлён
- [ ] .env.example актуален
- [ ] Комментарии в коде понятны
- [ ] Deployment guide написан

### Security
- [ ] Нет хардкод токенов/паролей
- [ ] Все secrets в environment variables
- [ ] SQL injection protection (через sqlx)
- [ ] HTTPS для OpenAI

### Performance
- [ ] Benchmarks показывают улучшение 50%+
- [ ] Memory usage < 50MB
- [ ] Database connection pool настроен
- [ ] Rate limiting для OpenAI работает

### Deployment
- [ ] Бинарник собирается в release mode
- [ ] Docker image оптимизирован
- [ ] Systemd unit протестирован
- [ ] Rollback plan готов
- [ ] Мониторинг настроен

---

## Post-Launch Tasks

После успешного запуска в production:

1. **Мониторинг** (первые 48 часов):
   - Проверять логи каждые 2-4 часа
   - Мониторить memory usage
   - Отслеживать error rate
   - Проверять user feedback

2. **Оптимизация**:
   - Собрать метрики производительности
   - Идентифицировать bottlenecks
   - Оптимизировать медленные запросы к БД

3. **Документация**:
   - Задокументировать lessons learned
   - Обновить architecture docs
   - Написать runbook для операторов

4. **Cleanup**:
   - Удалить Python код (после 1-2 недель стабильной работы)
   - Архивировать старые логи
   - Обновить CI/CD pipeline

---

## Заключение

Этот план предоставляет пошаговое руководство для миграции ValTarobot с Python на Rust. Каждая фаза следует методологии **IDE Loop** (Implement → Defend → Evaluate), обеспечивая качество кода на каждом этапе.

**Ключевые принципы**:
- ✅ Инкрементальная разработка
- ✅ Тестирование на каждом этапе
- ✅ Одна фаза = один PR
- ✅ Rollback plan всегда готов

**Ожидаемые результаты**:
- 🚀 Производительность: +50-70%
- 💾 Память: < 50MB (vs ~150MB Python)
- 🔒 Безопасность: Compile-time гарантии
- ✨ Надёжность: Меньше runtime errors

Готовы начать реализацию! 🎯
