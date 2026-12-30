use crate::error::BotResult;
use crate::services::storage::get_button_text;
use sqlx::PgPool;
use teloxide::types::{InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo};
use url::Url;

/// Create main menu keyboard with daily card, custom spread, and mini-app buttons
pub async fn main_menu_keyboard(
    pool: &PgPool,
    mini_app_url: &str,
) -> BotResult<InlineKeyboardMarkup> {
    let mut buttons = Vec::new();

    // Daily card button (if visible)
    if let Some(daily_text) = get_button_text(pool, "daily_button").await? {
        buttons.push(vec![InlineKeyboardButton::callback(daily_text, "daily")]);
    }

    // Custom spread button (if visible)
    if let Some(custom_text) = get_button_text(pool, "custom_button").await? {
        buttons.push(vec![InlineKeyboardButton::callback(custom_text, "custom")]);
    }

    // Mini app button
    tracing::debug!("Parsing mini_app_url: '{}'", mini_app_url);
    let web_app_url = Url::parse(mini_app_url).map_err(|e| {
        tracing::error!("Failed to parse mini_app_url '{}': {}", mini_app_url, e);
        crate::error::BotError::Config(anyhow::anyhow!("Invalid mini app URL: {}", e))
    })?;

    buttons.push(vec![InlineKeyboardButton::web_app(
        "🔮 Открыть приложение",
        WebAppInfo { url: web_app_url },
    )]);

    Ok(InlineKeyboardMarkup::new(buttons))
}

/// Create gender selection keyboard for onboarding
pub fn gender_keyboard() -> InlineKeyboardMarkup {
    InlineKeyboardMarkup::new(vec![
        vec![InlineKeyboardButton::callback("Мужчина", "gender_male")],
        vec![InlineKeyboardButton::callback("Женщина", "gender_female")],
    ])
}

/// Create layout selection keyboard for custom spreads
#[allow(dead_code)]
pub async fn layout_keyboard(pool: &PgPool) -> BotResult<InlineKeyboardMarkup> {
    let mut buttons = Vec::new();

    // One card layout
    if let Some(text) = get_button_text(pool, "one_card_button").await? {
        buttons.push(vec![InlineKeyboardButton::callback(text, "layout_single")]);
    }

    // Three cards layout
    if let Some(text) = get_button_text(pool, "three_cards_button").await? {
        buttons.push(vec![InlineKeyboardButton::callback(text, "layout_three")]);
    }

    // Celtic cross layout
    if let Some(text) = get_button_text(pool, "celtic_cross_button").await? {
        buttons.push(vec![InlineKeyboardButton::callback(text, "layout_celtic")]);
    }

    Ok(InlineKeyboardMarkup::new(buttons))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_gender_keyboard() {
        let keyboard = gender_keyboard();
        assert_eq!(keyboard.inline_keyboard.len(), 2);
        assert_eq!(keyboard.inline_keyboard[0][0].text, "Мужчина");
        assert_eq!(keyboard.inline_keyboard[1][0].text, "Женщина");
    }

    #[sqlx::test]
    async fn test_main_menu_keyboard(pool: PgPool) {
        // Insert test buttons
        sqlx::query(
            "INSERT INTO buttons (button_id, text, category, is_visible) VALUES ($1, $2, $3, $4)",
        )
        .bind("daily_button")
        .bind("Карта дня")
        .bind("main")
        .bind(true)
        .execute(&pool)
        .await
        .unwrap();

        let keyboard = main_menu_keyboard(&pool, "https://test.com").await.unwrap();
        assert!(keyboard.inline_keyboard.len() >= 2); // At least daily + mini app
    }
}
