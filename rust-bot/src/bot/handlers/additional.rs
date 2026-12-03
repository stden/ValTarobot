use sqlx::PgPool;
use std::sync::Arc;
use teloxide::prelude::*;

use crate::bot::{keyboards, states::BotState};
use crate::config::Config;
use crate::services::{card::CardService, reading::ReadingService};

pub type MyDialogue = Dialogue<BotState, teloxide::dispatching::dialogue::InMemStorage<BotState>>;

/// Handler for /help command
/// Shows bot usage instructions
pub async fn help_command(
    bot: Bot,
    msg: Message,
    _dialogue: MyDialogue,
    pool: Arc<PgPool>,
) -> Result<(), Box<dyn std::error::Error + Send + Sync>> {
    let telegram_id = msg.from().map(|u| u.id.0 as i64).unwrap_or(0);

    tracing::info!("Help command from user {}", telegram_id);

    let help_text = "🔮 *Бот ValTarobot*\n\n\
        Я помогу вам получить предсказание с помощью карт Таро\\.\n\n\
        *Доступные команды:*\n\
        • /start \\- Главное меню\n\
        • /daily \\- Карта дня \\(раз в 24 часа\\)\n\
        • /history \\- История ваших раскладов\n\
        • /help \\- Эта справка\n\n\
        *Типы раскладов:*\n\
        • *Карта дня* \\- одна карта, доступна раз в 24 часа\n\
        • *1 карта* \\- быстрый ответ на вопрос\n\
        • *3 карты* \\- прошлое, настоящее, будущее\n\
        • *Кельтский крест* \\- глубокий анализ ситуации \\(10 карт\\)\n\n\
        _Все интерпретации улучшены с помощью AI для более точных предсказаний\\._";

    bot.send_message(msg.chat.id, help_text)
        .parse_mode(teloxide::types::ParseMode::MarkdownV2)
        .await?;

    tracing::info!("Help sent to user {}", telegram_id);

    Ok(())
}

/// Handler for /history command
/// Shows user's reading history
pub async fn history_command(
    bot: Bot,
    msg: Message,
    _dialogue: MyDialogue,
    pool: Arc<PgPool>,
) -> Result<(), Box<dyn std::error::Error + Send + Sync>> {
    let telegram_id = msg.from().map(|u| u.id.0 as i64).unwrap_or(0);

    tracing::info!("History command from user {}", telegram_id);

    let reading_service = ReadingService::new((*pool).clone());
    let card_service = CardService::new((*pool).clone());

    // Get last 10 readings
    let readings = reading_service.get_user_readings(telegram_id, 10).await?;

    if readings.is_empty() {
        bot.send_message(
            msg.chat.id,
            "У вас пока нет раскладов\\. Нажмите /start чтобы начать\\!",
        )
        .parse_mode(teloxide::types::ParseMode::MarkdownV2)
        .await?;
        return Ok(());
    }

    let mut text = "📜 *Ваши последние расклады:*\n\n".to_string();

    for (i, reading) in readings.iter().enumerate() {
        let layout_name = match reading.layout_type.as_str() {
            "daily" => "Карта дня",
            "single" => "1 карта",
            "three" => "3 карты",
            "celtic_cross" => "Кельтский крест",
            _ => "Расклад",
        };

        let date_str = reading.timestamp.format("%d\\.%m\\.%Y %H:%M").to_string();

        // Get cards for this reading
        let (_reading, cards) = reading_service.get_reading_with_cards(&reading.reading_id).await?;

        let cards_count = cards.len();

        // Get first card name as a preview
        let card_preview = if let Some(first_card) = cards.first() {
            match card_service.get_card_by_key(&first_card.card_id).await {
                Ok(card) => {
                    let escaped_name = escape_markdown(&card.name);
                    if cards_count > 1 {
                        format!("{} \\+ еще {}", escaped_name, cards_count - 1)
                    } else {
                        escaped_name
                    }
                }
                Err(_) => format!("{} карт", cards_count),
            }
        } else {
            "Карты".to_string()
        };

        text.push_str(&format!(
            "{}\\. *{}* \\({}\\)\n   📅 {}\n   🎴 {}\n\n",
            i + 1,
            escape_markdown(layout_name),
            cards_count,
            date_str,
            card_preview
        ));
    }

    text.push_str("_Используйте /start для нового расклада\\._");

    bot.send_message(msg.chat.id, text)
        .parse_mode(teloxide::types::ParseMode::MarkdownV2)
        .await?;

    tracing::info!(
        "History sent to user {} ({} readings)",
        telegram_id,
        readings.len()
    );

    Ok(())
}

/// Handler for back_to_menu callback
/// Returns user to main menu
pub async fn back_to_menu_callback(
    bot: Bot,
    q: CallbackQuery,
    dialogue: MyDialogue,
    pool: Arc<PgPool>,
    config: Arc<Config>,
) -> Result<(), Box<dyn std::error::Error + Send + Sync>> {
    let telegram_id = q.from.id.0 as i64;

    tracing::info!("Back to menu from user {}", telegram_id);

    bot.answer_callback_query(q.id.clone()).await?;

    // Get main menu keyboard
    let keyboard = keyboards::main_menu_keyboard(&pool, &config.mini_app_url).await?;

    let text = "🔮 *Главное меню*\n\nВыберите действие:";

    if let Some(message) = q.message {
        bot.edit_message_text(message.chat().id, message.id(), text)
            .reply_markup(keyboard)
            .parse_mode(teloxide::types::ParseMode::MarkdownV2)
            .await?;
    }

    // Update dialogue state
    dialogue.update(BotState::ChoosingLayout).await?;

    tracing::info!("Returned to menu for user {}", telegram_id);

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
