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
    #[allow(dead_code)]
    pub rust_log: String,
}

impl Config {
    pub fn from_env() -> Result<Self> {
        dotenvy::dotenv().ok();

        Ok(Self {
            telegram_token: env::var("TELEGRAM_BOT_TOKEN")
                .context("TELEGRAM_BOT_TOKEN must be set")?,

            database_url: env::var("DATABASE_URL").context("DATABASE_URL must be set")?,

            db_max_connections: env::var("DB_MAX_CONNECTIONS")
                .unwrap_or_else(|_| "20".to_string())
                .parse()
                .context("DB_MAX_CONNECTIONS must be a number")?,

            openai_api_key: env::var("OPENAI_API_KEY").context("OPENAI_API_KEY must be set")?,

            openai_model: env::var("OPENAI_MODEL").unwrap_or_else(|_| "gpt-4o-mini".to_string()),

            mini_app_url: env::var("MINI_APP_URL")
                .unwrap_or_else(|_| "https://your-domain.com/mini-app".to_string()),

            rust_log: env::var("RUST_LOG").unwrap_or_else(|_| "info".to_string()),
        })
    }
}
