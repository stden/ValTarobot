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
    #[sqlx(rename = "last_daily_reading")]
    pub last_reading_date: Option<DateTime<Utc>>,
    pub onboarding_completed: bool,
}

#[derive(Debug, Clone, FromRow, Serialize, Deserialize)]
pub struct TarotCard {
    pub id: i32,
    #[sqlx(rename = "card_id")]
    pub key: String,
    pub name: String,
    pub description: Option<String>,
    pub upright_meaning: Option<String>,
    pub reversed_meaning: Option<String>,
    pub image_url: Option<String>,
}

#[derive(Debug, Clone, FromRow, Serialize, Deserialize)]
pub struct Reading {
    pub reading_id: String,
    pub telegram_id: i64,
    pub layout_type: String,
    #[sqlx(rename = "created_at")]
    pub timestamp: DateTime<Utc>,
    pub question: Option<String>,
    pub interpretation: Option<String>,
}

#[derive(Debug, Clone, FromRow, Serialize, Deserialize)]
pub struct ReadingCard {
    pub reading_id: String,
    pub card_id: String,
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
    pub id: i32,
    pub key: String,
    pub text: String,
    pub callback_data: Option<String>,
    pub url: Option<String>,
    pub is_visible: Option<bool>,
    pub order: Option<i32>,
    pub parent_menu: Option<String>,
    pub required_premium: Option<bool>,
    pub created_at: Option<chrono::NaiveDateTime>,
    pub updated_at: Option<chrono::NaiveDateTime>,
}
