use sqlx::PgPool;
use std::sync::Arc;
use teloxide::prelude::*;
use teloxide::types::{InlineKeyboardButton, InlineKeyboardMarkup};

use crate::bot::states::BotState;
use crate::config::Config;
use crate::services::{
    card::CardService,
    openai::OpenAIService,
    reading::{ReadingLayout, ReadingService},
};

pub type MyDialogue = Dialogue<BotState, teloxide::dispatching::dialogue::InMemStorage<BotState>>;

/// Handler for custom layout selection
/// Shows menu with available spread types
pub async fn custom_callback(
    bot: Bot,
    q: CallbackQuery,
    _dialogue: MyDialogue,
) -> Result<(), Box<dyn std::error::Error + Send + Sync>> {
    let text = "🔮 Выберите тип расклада:\n\n\
        • 1 карта - быстрый ответ на вопрос\n\
        • 3 карты - прошлое, настоящее, будущее\n\
        • Кельтский крест (10 карт) - глубокий анализ ситуации";

    let keyboard = InlineKeyboardMarkup::new(vec![
        vec![InlineKeyboardButton::callback(
            "🎴 1 карта",
            "layout_single",
        )],
        vec![InlineKeyboardButton::callback("🎴 3 карты", "layout_three")],
        vec![InlineKeyboardButton::callback(
            "🎴 Кельтский крест (10 карт)",
            "layout_celtic",
        )],
        vec![InlineKeyboardButton::callback(
            "◀️ Назад в меню",
            "back_to_menu",
        )],
    ]);

    bot.answer_callback_query(q.id.clone()).await?;

    if let Some(message) = q.message {
        bot.edit_message_text(message.chat().id, message.id(), text)
            .reply_markup(keyboard)
            .await?;
    }

    Ok(())
}

/// Handler for single card layout
pub async fn single_card_layout(
    bot: Bot,
    q: CallbackQuery,
    dialogue: MyDialogue,
    pool: Arc<PgPool>,
    config: Arc<Config>,
) -> Result<(), Box<dyn std::error::Error + Send + Sync>> {
    let telegram_id = q.from.id.0 as i64;

    tracing::info!("Single card layout request from user {}", telegram_id);

    // Create services
    let card_service = CardService::new((*pool).clone());
    let reading_service = ReadingService::new((*pool).clone());
    let openai_service =
        OpenAIService::new(config.openai_api_key.clone(), config.openai_model.clone());

    // Select random card
    let card = card_service.get_random_card().await?;
    let is_reversed = rand::random::<bool>();

    tracing::debug!(
        "Selected card: {} ({})",
        card.name,
        if is_reversed { "reversed" } else { "upright" }
    );

    // Get enhanced interpretation
    let interpretation = openai_service
        .enhance_interpretation_with_fallback(&card, is_reversed, "расклад на одну карту")
        .await;

    // Create reading
    reading_service
        .create_reading(
            telegram_id,
            ReadingLayout::Single,
            None,
            vec![(card.id, "single", is_reversed)],
        )
        .await?;

    // Format response
    let orientation = if is_reversed {
        "перевёрнутая"
    } else {
        "прямая"
    };
    let text = format!(
        "🔮 *Расклад на одну карту*\n\n*{}* ({})\n\n{}",
        card.name, orientation, interpretation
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

    tracing::info!("Single card sent to user {}", telegram_id);

    Ok(())
}

/// Handler for three card layout (past-present-future)
pub async fn three_card_layout(
    bot: Bot,
    q: CallbackQuery,
    dialogue: MyDialogue,
    pool: Arc<PgPool>,
    config: Arc<Config>,
) -> Result<(), Box<dyn std::error::Error + Send + Sync>> {
    let telegram_id = q.from.id.0 as i64;

    tracing::info!("Three card layout request from user {}", telegram_id);

    // Create services
    let card_service = CardService::new((*pool).clone());
    let reading_service = ReadingService::new((*pool).clone());
    let openai_service =
        OpenAIService::new(config.openai_api_key.clone(), config.openai_model.clone());

    // Select 3 random cards
    let cards = card_service.get_random_cards(3).await?;
    let positions = ["past", "present", "future"];
    let position_names = ["Прошлое", "Настоящее", "Будущее"];
    let position_emojis = ["⏮️", "▶️", "⏭️"];

    let mut reading_cards = Vec::new();
    let mut text_parts = vec!["🔮 *Расклад на три карты*\n".to_string()];

    for (i, card) in cards.iter().enumerate() {
        let is_reversed = rand::random::<bool>();
        reading_cards.push((card.id, positions[i], is_reversed));

        let context = format!("расклад на три карты, позиция: {}", positions[i]);
        let interpretation = openai_service
            .enhance_interpretation_with_fallback(card, is_reversed, &context)
            .await;

        let orientation = if is_reversed {
            "перевёрнутая"
        } else {
            "прямая"
        };
        text_parts.push(format!(
            "\n{} *{}*: *{}* ({})\n{}",
            position_emojis[i], position_names[i], card.name, orientation, interpretation
        ));
    }

    // Create reading
    reading_service
        .create_reading(telegram_id, ReadingLayout::Three, None, reading_cards)
        .await?;

    let text = text_parts.join("\n");

    // Answer callback and send message
    bot.answer_callback_query(q.id.clone()).await?;

    if let Some(message) = q.message {
        bot.send_message(message.chat().id, text)
            .parse_mode(teloxide::types::ParseMode::MarkdownV2)
            .await?;
    }

    // Update dialogue state
    dialogue.update(BotState::ChoosingLayout).await?;

    tracing::info!("Three card layout sent to user {}", telegram_id);

    Ok(())
}

/// Handler for Celtic Cross layout (10 cards)
pub async fn celtic_cross_layout(
    bot: Bot,
    q: CallbackQuery,
    dialogue: MyDialogue,
    pool: Arc<PgPool>,
    config: Arc<Config>,
) -> Result<(), Box<dyn std::error::Error + Send + Sync>> {
    let telegram_id = q.from.id.0 as i64;

    tracing::info!("Celtic Cross layout request from user {}", telegram_id);

    // Send "processing" message
    bot.answer_callback_query(q.id.clone())
        .text("Создаю расклад... Это может занять минуту.")
        .await?;

    // Create services
    let card_service = CardService::new((*pool).clone());
    let reading_service = ReadingService::new((*pool).clone());
    let openai_service =
        OpenAIService::new(config.openai_api_key.clone(), config.openai_model.clone());

    // Select 10 random cards
    let cards = card_service.get_random_cards(10).await?;
    let positions = [
        "present",
        "challenge",
        "past",
        "future",
        "above",
        "below",
        "advice",
        "external",
        "hopes_fears",
        "outcome",
    ];
    let position_names = [
        "Настоящее",
        "Препятствие",
        "Прошлое",
        "Будущее",
        "Сознательное",
        "Бессознательное",
        "Совет",
        "Окружение",
        "Надежды и страхи",
        "Итог",
    ];

    let mut reading_cards = Vec::new();
    let mut text_parts = vec!["🔮 *Кельтский крест \\(10 карт\\)*\n".to_string()];

    for (i, card) in cards.iter().enumerate() {
        let is_reversed = rand::random::<bool>();
        reading_cards.push((card.id, positions[i], is_reversed));

        let context = format!("кельтский крест, позиция: {}", positions[i]);
        let interpretation = openai_service
            .enhance_interpretation_with_fallback(card, is_reversed, &context)
            .await;

        let orientation = if is_reversed {
            "перевёрнутая"
        } else {
            "прямая"
        };

        // Escape special MarkdownV2 characters
        let card_name = escape_markdown(&card.name);
        let position_name = escape_markdown(position_names[i]);
        let interp = escape_markdown(&interpretation);

        text_parts.push(format!(
            "\n*{}\\. {}*: {} \\({}\\)\n{}",
            i + 1,
            position_name,
            card_name,
            orientation,
            interp
        ));
    }

    // Create reading
    reading_service
        .create_reading(telegram_id, ReadingLayout::CelticCross, None, reading_cards)
        .await?;

    let full_text = text_parts.join("\n");

    // Send message (split if too long)
    if let Some(message) = q.message {
        if full_text.len() > 4000 {
            // Split into chunks
            let chunks = split_text(&full_text, 4000);
            for chunk in chunks {
                bot.send_message(message.chat().id, chunk)
                    .parse_mode(teloxide::types::ParseMode::MarkdownV2)
                    .await?;
            }
        } else {
            bot.send_message(message.chat().id, full_text)
                .parse_mode(teloxide::types::ParseMode::MarkdownV2)
                .await?;
        }
    }

    // Update dialogue state
    dialogue.update(BotState::ChoosingLayout).await?;

    tracing::info!("Celtic Cross layout sent to user {}", telegram_id);

    Ok(())
}

/// Escape special characters for MarkdownV2
fn escape_markdown(text: &str) -> String {
    text.replace('_', "\\_")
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

/// Split text into chunks for Telegram message limits
fn split_text(text: &str, max_len: usize) -> Vec<String> {
    let mut chunks = Vec::new();
    let mut current_chunk = String::new();

    for line in text.lines() {
        if current_chunk.len() + line.len() + 1 > max_len && !current_chunk.is_empty() {
            chunks.push(current_chunk.clone());
            current_chunk.clear();
        }
        current_chunk.push_str(line);
        current_chunk.push('\n');
    }

    if !current_chunk.is_empty() {
        chunks.push(current_chunk);
    }

    chunks
}
