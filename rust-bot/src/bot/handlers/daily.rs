use chrono::{Duration, Utc};
use sqlx::PgPool;
use std::sync::Arc;
use teloxide::prelude::*;

use crate::bot::states::BotState;
use crate::config::Config;
use crate::services::{
    card::CardService,
    openai::OpenAIService,
    reading::{ReadingLayout, ReadingService},
    user,
};

pub type MyDialogue = Dialogue<BotState, teloxide::dispatching::dialogue::InMemStorage<BotState>>;

/// Handler for daily card callback
///
/// This is triggered when user clicks "Карта дня" button
pub async fn daily_callback(
    bot: Bot,
    q: CallbackQuery,
    dialogue: MyDialogue,
    pool: Arc<PgPool>,
    config: Arc<Config>,
) -> Result<(), Box<dyn std::error::Error + Send + Sync>> {
    let user_data = q.from;
    let telegram_id = user_data.id.0 as i64;

    tracing::info!("Daily card request from user {}", telegram_id);

    // Create services
    let card_service = CardService::new((*pool).clone());
    let reading_service = ReadingService::new((*pool).clone());
    let openai_service =
        OpenAIService::new(config.openai_api_key.clone(), config.openai_model.clone());

    // Check if user can get daily card (24h restriction)
    let user_result = user::get_user(&pool, telegram_id).await?;

    if let Some(last_reading) = user_result.last_reading_date {
        let now = Utc::now();
        let time_since_last = now - last_reading;

        if time_since_last < Duration::hours(24) {
            let hours_left = 24 - time_since_last.num_hours();
            let text = format!(
                "Карта дня уже была выдана. Приходите через {} часов!",
                hours_left
            );

            bot.answer_callback_query(q.id.clone()).await?;

            if let Some(message) = q.message {
                bot.send_message(message.chat().id, text).await?;
            }

            return Ok(());
        }
    }

    // Select random card
    let card = card_service.get_random_card().await?;
    let is_reversed = rand::random::<bool>();

    tracing::debug!(
        "Selected card: {} ({})",
        card.name,
        if is_reversed { "reversed" } else { "upright" }
    );

    // Get enhanced interpretation from OpenAI
    let interpretation = openai_service
        .enhance_interpretation_with_fallback(&card, is_reversed, "карта дня")
        .await;

    // Create reading
    reading_service
        .create_reading(
            telegram_id,
            ReadingLayout::Daily,
            None,
            vec![(card.id, "single", is_reversed)],
        )
        .await?;

    // Update last_reading_date
    user::update_last_reading(&pool, telegram_id).await?;

    // Format response
    let orientation = if is_reversed {
        "перевёрнутая"
    } else {
        "прямая"
    };

    // Escape for MarkdownV2
    let card_name = escape_markdown(&card.name);
    let orientation_escaped = escape_markdown(orientation);
    let interpretation_escaped = escape_markdown(&interpretation);

    let text = format!(
        "🔮 *Карта дня*\n\n*{}* \\({}\\)\n\n{}",
        card_name, orientation_escaped, interpretation_escaped
    );

    // Answer callback and send message
    bot.answer_callback_query(q.id.clone()).await?;

    if let Some(message) = q.message {
        bot.send_message(message.chat().id, text)
            .parse_mode(teloxide::types::ParseMode::MarkdownV2)
            .await?;
    }

    // Update dialogue state
    dialogue.update(BotState::ChoosingLayout).await?;

    tracing::info!("Daily card sent to user {}", telegram_id);

    Ok(())
}

/// Escape special characters for MarkdownV2
fn escape_markdown(text: &str) -> String {
    text.replace('\\', "\\\\")
        .replace('_', "\\_")
        .replace('*', "\\*")
        .replace('[', "\\[")
        .replace(']', "\\]")
        .replace('(', "\\(")
        .replace(')', "\\)")
        .replace('~', "\\~")
        .replace('`', "\\`")
        .replace('>', "\\>")
        .replace('#', "\\#")
        .replace('+', "\\+")
        .replace('-', "\\-")
        .replace('=', "\\=")
        .replace('|', "\\|")
        .replace('{', "\\{")
        .replace('}', "\\}")
        .replace('.', "\\.")
        .replace('!', "\\!")
}
