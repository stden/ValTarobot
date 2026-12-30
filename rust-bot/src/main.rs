mod bot;
mod config;
mod database;
mod error;
mod services;

use anyhow::Result;
use std::sync::Arc;
use teloxide::dispatching::dialogue::InMemStorage;
use teloxide::prelude::*;
use teloxide::types::ReplyMarkup;
use teloxide::utils::command::BotCommands;
use tracing_subscriber::{layer::SubscriberExt, util::SubscriberInitExt};

use bot::handlers::{additional, daily, layouts, start};
use bot::states::BotState;

#[tokio::main]
async fn main() -> Result<()> {
    tracing_subscriber::registry()
        .with(
            tracing_subscriber::EnvFilter::try_from_default_env()
                .unwrap_or_else(|_| "info,valtarobot=debug".into()),
        )
        .with(tracing_subscriber::fmt::layer())
        .init();

    tracing::info!("Starting ValTarobot Rust version (Fixed v3)");

    let config = config::Config::from_env()?;
    tracing::info!("Configuration loaded");

    let db_pool = Arc::new(
        database::pool::create_pool(&config.database_url, config.db_max_connections).await?,
    );
    tracing::info!("Database pool initialized");

    let bot = Bot::new(&config.telegram_token);
    tracing::info!("Bot initialized");

    let storage = InMemStorage::<BotState>::new();

    // Message handler - обрабатываем ВСЕ сообщения
    let message_handler = Update::filter_message()
        .enter_dialogue::<Message, InMemStorage<BotState>, BotState>()
        // Команды - используем filter_map для парсинга
        .branch(
            dptree::filter_map(|msg: Message| {
                msg.text().and_then(|text| {
                    if text.starts_with('/') {
                        Command::parse(text, "").ok()
                    } else {
                        None
                    }
                })
            })
            .endpoint(handle_command),
        )
        // Обработка текстовых сообщений для onboarding (ввод имени)
        .branch(
            dptree::filter(|msg: Message, state: BotState| {
                msg.text().is_some()
                    && matches!(
                        state,
                        BotState::Onboarding(bot::states::OnboardingState::AskingName)
                    )
            })
            .endpoint(start::receive_name),
        )
        // Fallback
        .branch(dptree::endpoint(handle_fallback_message));

    // Callback query handler
    let callback_handler = Update::filter_callback_query()
        .enter_dialogue::<CallbackQuery, InMemStorage<BotState>, BotState>()
        .branch(
            dptree::filter(|state: BotState| {
                matches!(
                    state,
                    BotState::Onboarding(bot::states::OnboardingState::AskingGender { .. })
                )
            })
            .endpoint(start::receive_gender_callback),
        )
        .branch(
            dptree::filter(|q: CallbackQuery| {
                q.data.as_ref().map(|d| d == "daily").unwrap_or(false)
            })
            .endpoint(daily::daily_callback),
        )
        .branch(
            dptree::filter(|q: CallbackQuery| {
                q.data.as_ref().map(|d| d == "custom").unwrap_or(false)
            })
            .endpoint(layouts::custom_callback),
        )
        .branch(
            dptree::filter(|q: CallbackQuery| {
                q.data
                    .as_ref()
                    .map(|d| d == "layout_single")
                    .unwrap_or(false)
            })
            .endpoint(layouts::single_card_layout),
        )
        .branch(
            dptree::filter(|q: CallbackQuery| {
                q.data
                    .as_ref()
                    .map(|d| d == "layout_three")
                    .unwrap_or(false)
            })
            .endpoint(layouts::three_card_layout),
        )
        .branch(
            dptree::filter(|q: CallbackQuery| {
                q.data
                    .as_ref()
                    .map(|d| d == "layout_celtic")
                    .unwrap_or(false)
            })
            .endpoint(layouts::celtic_cross_layout),
        )
        .branch(
            dptree::filter(|q: CallbackQuery| {
                q.data
                    .as_ref()
                    .map(|d| d == "back_to_menu")
                    .unwrap_or(false)
            })
            .endpoint(additional::back_to_menu_callback),
        );

    let handler = dptree::entry()
        .branch(message_handler)
        .branch(callback_handler);

    tracing::info!("Bot is ready! Polling for updates...");

    let config = Arc::new(config);

    Dispatcher::builder(bot, handler)
        .dependencies(dptree::deps![storage, db_pool, config])
        .default_handler(|upd| async move {
            tracing::debug!("Unhandled: {:?}", upd);
        })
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
    #[command(description = "Сложный расклад")]
    Complex,
}

async fn handle_command(
    bot: Bot,
    msg: Message,
    cmd: Command,
    dialogue: start::MyDialogue,
    pool: Arc<sqlx::PgPool>,
    config: Arc<config::Config>,
) -> Result<(), Box<dyn std::error::Error + Send + Sync>> {
    let _ = dialogue.update(BotState::Idle).await;
    tracing::info!("Command: {:?}", std::mem::discriminant(&cmd));

    match cmd {
        Command::Start => {
            start::start_command(bot, msg, dialogue, pool, config.mini_app_url.clone()).await
        }
        Command::Help => additional::help_command(bot, msg, dialogue, pool).await,
        Command::History => additional::history_command(bot, msg, dialogue, pool).await,
        Command::Daily => {
            use teloxide::types::{InlineKeyboardButton, InlineKeyboardMarkup};
            let kb = InlineKeyboardMarkup::new(vec![vec![InlineKeyboardButton::callback(
                "🎴 Получить карту дня",
                "daily",
            )]]);
            bot.send_message(msg.chat.id, "Нажмите кнопку:")
                .reply_markup(ReplyMarkup::InlineKeyboard(kb))
                .await?;
            Ok(())
        }
        Command::Complex => {
            use teloxide::types::{InlineKeyboardButton, InlineKeyboardMarkup};
            let kb = InlineKeyboardMarkup::new(vec![
                vec![InlineKeyboardButton::callback(
                    "🎴 Одна карта",
                    "layout_single",
                )],
                vec![InlineKeyboardButton::callback(
                    "🎴🎴🎴 Три карты",
                    "layout_three",
                )],
                vec![InlineKeyboardButton::callback(
                    "✨ Кельтский крест",
                    "layout_celtic",
                )],
            ]);
            bot.send_message(msg.chat.id, "Выберите расклад:")
                .reply_markup(ReplyMarkup::InlineKeyboard(kb))
                .await?;
            Ok(())
        }
    }
}

async fn handle_fallback_message(
    bot: Bot,
    msg: Message,
    dialogue: start::MyDialogue,
    _pool: Arc<sqlx::PgPool>,
) -> Result<(), Box<dyn std::error::Error + Send + Sync>> {
    bot.send_message(msg.chat.id, "Используйте /start или /help")
        .await?;
    let _ = dialogue.update(BotState::Idle).await;
    Ok(())
}
