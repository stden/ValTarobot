use crate::bot::keyboards::{gender_keyboard, main_menu_keyboard};
use crate::bot::states::{BotState, OnboardingState};
use crate::config::Config;
use crate::services::{storage, user};
use sqlx::PgPool;
use std::collections::HashMap;
use std::sync::Arc;
use teloxide::dispatching::dialogue::InMemStorage;
use teloxide::prelude::*;
use teloxide::types::ParseMode;

pub type MyDialogue = Dialogue<BotState, InMemStorage<BotState>>;
type HandlerResult = Result<(), Box<dyn std::error::Error + Send + Sync>>;

/// Handle /start command
pub async fn start_command(
    bot: Bot,
    msg: Message,
    dialogue: MyDialogue,
    pool: Arc<PgPool>,
    mini_app_url: String,
) -> HandlerResult {
    let user_info = msg.from.as_ref().ok_or("No user in message")?;

    // Register user
    user::register_user(
        &pool,
        user_info.id.0 as i64,
        user_info.username.as_deref(),
        Some(&user_info.first_name),
        user_info.last_name.as_deref(),
    )
    .await?;

    // Check onboarding status
    let user_data = user::get_user(&pool, user_info.id.0 as i64).await?;

    if !user_data.onboarding_completed {
        // Start onboarding
        bot.send_message(
            msg.chat.id,
            "Привет! Я Валерия, твой персональный таролог. \
            Прежде чем мы начнем, я хотела бы узнать тебя получше. \
            Как тебя зовут?",
        )
        .await?;

        dialogue
            .update(BotState::Onboarding(OnboardingState::AskingName))
            .await?;
        return Ok(());
    }

    // User already completed onboarding - show main menu
    let display_name = user_data
        .display_name
        .as_deref()
        .unwrap_or(&user_info.first_name);

    let mut vars = HashMap::new();
    vars.insert("user_first_name", display_name);

    let greeting = storage::get_text_with_vars(&pool, "start_greeting", vars).await?;
    let choose_option = storage::get_text(&pool, "choose_option").await?;

    let keyboard = main_menu_keyboard(&pool, &mini_app_url).await?;

    bot.send_message(msg.chat.id, format!("{}\n\n{}", greeting, choose_option))
        .reply_markup(keyboard)
        .parse_mode(ParseMode::Html)
        .await?;

    dialogue.update(BotState::ChoosingLayout).await?;

    Ok(())
}

/// Handle name input during onboarding
pub async fn receive_name(bot: Bot, msg: Message, dialogue: MyDialogue) -> HandlerResult {
    let name = msg.text().ok_or("No text in message")?.trim().to_string();

    bot.send_message(
        msg.chat.id,
        format!(
            "Приятно познакомиться, {}! Теперь, пожалуйста, выбери свой пол:",
            name
        ),
    )
    .reply_markup(gender_keyboard())
    .await?;

    dialogue
        .update(BotState::Onboarding(OnboardingState::AskingGender { name }))
        .await?;

    Ok(())
}

/// Handle gender selection during onboarding
pub async fn receive_gender_callback(
    bot: Bot,
    q: CallbackQuery,
    dialogue: MyDialogue,
    pool: Arc<PgPool>,
    config: Arc<Config>,
    state: BotState,
) -> HandlerResult {
    // Extract name from state
    let name = if let BotState::Onboarding(OnboardingState::AskingGender { name }) = state {
        name
    } else {
        return Ok(());
    };
    bot.answer_callback_query(q.id.clone()).await?;

    let gender = match q.data.as_deref() {
        Some("gender_male") => "male",
        Some("gender_female") => "female",
        _ => return Ok(()),
    };

    let user_id = q.from.id.0 as i64;

    // Complete onboarding
    user::complete_onboarding(&pool, user_id, &name, gender).await?;

    // Show main menu
    let mut vars = HashMap::new();
    vars.insert("user_first_name", name.as_str());

    let greeting = storage::get_text_with_vars(&pool, "start_greeting", vars).await?;
    let choose_option = storage::get_text(&pool, "choose_option").await?;

    let keyboard = main_menu_keyboard(&pool, &config.mini_app_url).await?;

    if let Some(message) = q.message {
        let chat = message.chat();
        bot.edit_message_text(
            chat.id,
            message.id(),
            format!(
                "Спасибо! Данные сохранены.\n\n{}\n\n{}",
                greeting, choose_option
            ),
        )
        .reply_markup(keyboard)
        .await?;
    }

    dialogue.update(BotState::ChoosingLayout).await?;

    Ok(())
}
