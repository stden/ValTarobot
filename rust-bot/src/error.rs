use thiserror::Error;

pub type BotResult<T> = Result<T, BotError>;

#[derive(Debug, Error)]
pub enum BotError {
    #[error("Database error: {0}")]
    Database(#[from] sqlx::Error),

    #[error("Telegram API error: {0}")]
    Telegram(#[from] teloxide::RequestError),

    #[error("HTTP error: {0}")]
    Http(#[from] reqwest::Error),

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
    #[allow(dead_code)]
    DailyCardUnavailable(String),

    #[error("Internal error: {0}")]
    Internal(String),
}
