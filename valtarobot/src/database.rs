use crate::config::DatabaseConfig;
use crate::models::*;
use anyhow::Result;
use chrono::Utc;
use sqlx::postgres::PgPoolOptions;
use sqlx::{Pool, Postgres};
use std::time::Duration;
use uuid::Uuid;

pub type DbPool = Pool<Postgres>;

pub async fn create_pool(config: &DatabaseConfig) -> Result<DbPool> {
    let pool = PgPoolOptions::new()
        .max_connections(config.pool_size)
        .acquire_timeout(Duration::from_secs(config.pool_timeout))
        .idle_timeout(Duration::from_secs(config.pool_recycle))
        .connect(&config.database_url)
        .await?;

    Ok(pool)
}

/// Initialize database tables
pub async fn initialize_database(pool: &DbPool) -> Result<()> {
    // Run migrations - in production, use a proper migration tool like sqlx-cli
    sqlx::query(
        r#"
        CREATE TABLE IF NOT EXISTS cards (
            id SERIAL PRIMARY KEY,
            name VARCHAR(255) NOT NULL,
            description TEXT,
            upright_meaning TEXT,
            reversed_meaning TEXT,
            image_url TEXT
        );
        "#,
    )
    .execute(pool)
    .await?;

    sqlx::query(
        r#"
        CREATE TABLE IF NOT EXISTS users (
            id SERIAL PRIMARY KEY,
            telegram_id BIGINT UNIQUE NOT NULL,
            username VARCHAR(255),
            first_name VARCHAR(255),
            last_name VARCHAR(255),
            created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
        );
        "#,
    )
    .execute(pool)
    .await?;

    sqlx::query(
        r#"
        CREATE TABLE IF NOT EXISTS readings (
            id UUID PRIMARY KEY,
            user_id INTEGER NOT NULL REFERENCES users(id),
            layout_type VARCHAR(100) NOT NULL,
            timestamp TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
            question TEXT
        );
        "#,
    )
    .execute(pool)
    .await?;

    sqlx::query(
        r#"
        CREATE TABLE IF NOT EXISTS reading_cards (
            id SERIAL PRIMARY KEY,
            reading_id UUID NOT NULL REFERENCES readings(id),
            card_id INTEGER NOT NULL REFERENCES cards(id),
            position VARCHAR(100),
            is_reversed BOOLEAN DEFAULT FALSE
        );
        "#,
    )
    .execute(pool)
    .await?;

    sqlx::query(
        r#"
        CREATE TABLE IF NOT EXISTS daily_readings (
            user_id INTEGER PRIMARY KEY REFERENCES users(id),
            last_reading TIMESTAMP WITH TIME ZONE DEFAULT NOW()
        );
        "#,
    )
    .execute(pool)
    .await?;

    sqlx::query(
        r#"
        CREATE TABLE IF NOT EXISTS bot_texts (
            id SERIAL PRIMARY KEY,
            key VARCHAR(255) UNIQUE NOT NULL,
            text TEXT NOT NULL,
            description TEXT
        );
        "#,
    )
    .execute(pool)
    .await?;

    sqlx::query(
        r#"
        CREATE TABLE IF NOT EXISTS buttons (
            id SERIAL PRIMARY KEY,
            key VARCHAR(255) UNIQUE NOT NULL,
            text VARCHAR(255) NOT NULL,
            callback_data TEXT,
            url TEXT
        );
        "#,
    )
    .execute(pool)
    .await?;

    sqlx::query(
        r#"
        CREATE TABLE IF NOT EXISTS openai_prompts (
            id SERIAL PRIMARY KEY,
            key VARCHAR(255) UNIQUE NOT NULL,
            prompt_template TEXT NOT NULL,
            description TEXT
        );
        "#,
    )
    .execute(pool)
    .await?;

    sqlx::query(
        r#"
        CREATE TABLE IF NOT EXISTS payments (
            id UUID PRIMARY KEY,
            user_id INTEGER NOT NULL REFERENCES users(id),
            amount INTEGER NOT NULL,
            currency VARCHAR(10) NOT NULL,
            status VARCHAR(50) NOT NULL,
            created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
            stripe_payment_id TEXT
        );
        "#,
    )
    .execute(pool)
    .await?;

    Ok(())
}

// User operations
pub async fn get_or_create_user(
    pool: &DbPool,
    telegram_id: i64,
    username: Option<String>,
    first_name: Option<String>,
    last_name: Option<String>,
) -> Result<User> {
    let user = sqlx::query_as::<_, User>("SELECT * FROM users WHERE telegram_id = $1")
        .bind(telegram_id)
        .fetch_optional(pool)
        .await?;

    if let Some(user) = user {
        Ok(user)
    } else {
        let user = sqlx::query_as::<_, User>(
            "INSERT INTO users (telegram_id, username, first_name, last_name, created_at)
             VALUES ($1, $2, $3, $4, $5)
             RETURNING *",
        )
        .bind(telegram_id)
        .bind(username)
        .bind(first_name)
        .bind(last_name)
        .bind(Utc::now())
        .fetch_one(pool)
        .await?;
        Ok(user)
    }
}

// Card operations
pub async fn get_all_cards(pool: &DbPool) -> Result<Vec<Card>> {
    let cards = sqlx::query_as::<_, Card>("SELECT * FROM cards ORDER BY id")
        .fetch_all(pool)
        .await?;
    Ok(cards)
}

pub async fn get_card_by_id(pool: &DbPool, card_id: i32) -> Result<Option<Card>> {
    let card = sqlx::query_as::<_, Card>("SELECT * FROM cards WHERE id = $1")
        .bind(card_id)
        .fetch_optional(pool)
        .await?;
    Ok(card)
}

// Reading operations
pub async fn create_reading(
    pool: &DbPool,
    user_id: i32,
    layout_type: String,
    question: Option<String>,
) -> Result<Reading> {
    let reading = sqlx::query_as::<_, Reading>(
        "INSERT INTO readings (id, user_id, layout_type, timestamp, question)
         VALUES ($1, $2, $3, $4, $5)
         RETURNING *",
    )
    .bind(Uuid::new_v4())
    .bind(user_id)
    .bind(layout_type)
    .bind(Utc::now())
    .bind(question)
    .fetch_one(pool)
    .await?;
    Ok(reading)
}

pub async fn add_card_to_reading(
    pool: &DbPool,
    reading_id: Uuid,
    card_id: i32,
    position: Option<String>,
    is_reversed: bool,
) -> Result<ReadingCard> {
    let reading_card = sqlx::query_as::<_, ReadingCard>(
        "INSERT INTO reading_cards (reading_id, card_id, position, is_reversed)
         VALUES ($1, $2, $3, $4)
         RETURNING *",
    )
    .bind(reading_id)
    .bind(card_id)
    .bind(position)
    .bind(is_reversed)
    .fetch_one(pool)
    .await?;
    Ok(reading_card)
}

pub async fn get_user_readings(pool: &DbPool, user_id: i32, limit: i64) -> Result<Vec<Reading>> {
    let readings = sqlx::query_as::<_, Reading>(
        "SELECT * FROM readings WHERE user_id = $1 ORDER BY timestamp DESC LIMIT $2",
    )
    .bind(user_id)
    .bind(limit)
    .fetch_all(pool)
    .await?;
    Ok(readings)
}

// Daily reading operations
pub async fn can_do_daily_reading(pool: &DbPool, user_id: i32) -> Result<bool> {
    let daily =
        sqlx::query_as::<_, DailyReading>("SELECT * FROM daily_readings WHERE user_id = $1")
            .bind(user_id)
            .fetch_optional(pool)
            .await?;

    match daily {
        None => Ok(true),
        Some(daily) => {
            let now = Utc::now();
            let last = daily.last_reading;
            Ok(now.date_naive() > last.date_naive())
        }
    }
}

pub async fn update_daily_reading(pool: &DbPool, user_id: i32) -> Result<()> {
    sqlx::query(
        "INSERT INTO daily_readings (user_id, last_reading)
         VALUES ($1, $2)
         ON CONFLICT (user_id) DO UPDATE SET last_reading = $2",
    )
    .bind(user_id)
    .bind(Utc::now())
    .execute(pool)
    .await?;
    Ok(())
}

// Bot text operations
pub async fn get_text(pool: &DbPool, key: &str) -> Result<Option<String>> {
    let text = sqlx::query_scalar::<_, String>("SELECT text FROM bot_texts WHERE key = $1")
        .bind(key)
        .fetch_optional(pool)
        .await?;
    Ok(text)
}

pub async fn get_all_bot_texts(pool: &DbPool) -> Result<Vec<BotText>> {
    let texts = sqlx::query_as::<_, BotText>("SELECT * FROM bot_texts ORDER BY key")
        .fetch_all(pool)
        .await?;
    Ok(texts)
}

pub async fn update_bot_text(pool: &DbPool, key: &str, text: &str) -> Result<()> {
    sqlx::query(
        "INSERT INTO bot_texts (key, text) VALUES ($1, $2)
         ON CONFLICT (key) DO UPDATE SET text = $2",
    )
    .bind(key)
    .bind(text)
    .execute(pool)
    .await?;
    Ok(())
}

// Button operations
pub async fn get_all_buttons(pool: &DbPool) -> Result<Vec<Button>> {
    let buttons = sqlx::query_as::<_, Button>("SELECT * FROM buttons ORDER BY key")
        .fetch_all(pool)
        .await?;
    Ok(buttons)
}

// OpenAI prompt operations
pub async fn get_prompt(pool: &DbPool, key: &str) -> Result<Option<String>> {
    let prompt = sqlx::query_scalar::<_, String>(
        "SELECT prompt_template FROM openai_prompts WHERE key = $1",
    )
    .bind(key)
    .fetch_optional(pool)
    .await?;
    Ok(prompt)
}
