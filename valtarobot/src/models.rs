use chrono::{DateTime, Utc};
use serde::{Deserialize, Serialize};
use sqlx::FromRow;
use uuid::Uuid;

/// Tarot card model
#[derive(Debug, Clone, Serialize, Deserialize, FromRow)]
pub struct Card {
    pub id: i32,
    pub name: String,
    pub description: Option<String>,
    pub upright_meaning: Option<String>,
    pub reversed_meaning: Option<String>,
    pub image_url: Option<String>,
}

/// User model
#[derive(Debug, Clone, Serialize, Deserialize, FromRow)]
pub struct User {
    pub id: i32,
    pub telegram_id: i64,
    pub username: Option<String>,
    pub first_name: Option<String>,
    pub last_name: Option<String>,
    pub created_at: DateTime<Utc>,
}

/// Reading model
#[derive(Debug, Clone, Serialize, Deserialize, FromRow)]
pub struct Reading {
    pub id: Uuid,
    pub user_id: i32,
    pub layout_type: String,
    pub timestamp: DateTime<Utc>,
    pub question: Option<String>,
}

/// Card in a reading with position
#[derive(Debug, Clone, Serialize, Deserialize, FromRow)]
pub struct ReadingCard {
    pub id: i32,
    pub reading_id: Uuid,
    pub card_id: i32,
    pub position: Option<String>,
    pub is_reversed: bool,
}

/// Daily reading tracker
#[derive(Debug, Clone, Serialize, Deserialize, FromRow)]
pub struct DailyReading {
    pub user_id: i32,
    pub last_reading: DateTime<Utc>,
}

/// Bot text messages
#[derive(Debug, Clone, Serialize, Deserialize, FromRow)]
pub struct BotText {
    pub id: i32,
    pub key: String,
    pub text: String,
    pub description: Option<String>,
}

/// Button configuration
#[derive(Debug, Clone, Serialize, Deserialize, FromRow)]
pub struct Button {
    pub id: i32,
    pub key: String,
    pub text: String,
    pub callback_data: Option<String>,
    pub url: Option<String>,
}

/// OpenAI prompt template
#[derive(Debug, Clone, Serialize, Deserialize, FromRow)]
pub struct OpenAIPrompt {
    pub id: i32,
    pub key: String,
    pub prompt_template: String,
    pub description: Option<String>,
}

/// Payment record
#[derive(Debug, Clone, Serialize, Deserialize, FromRow)]
pub struct Payment {
    pub id: Uuid,
    pub user_id: i32,
    pub amount: i32,
    pub currency: String,
    pub status: String,
    pub created_at: DateTime<Utc>,
    pub stripe_payment_id: Option<String>,
}
