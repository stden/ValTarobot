use crate::config::Config;
use crate::database::{self, DbPool};
use anyhow::Result;
use rand::seq::IndexedRandom;
use teloxide::{
    dispatching::{
        dialogue::{self, InMemStorage},
        UpdateHandler,
    },
    prelude::*,
    types::{InlineKeyboardButton, InlineKeyboardMarkup, MaybeInaccessibleMessage},
    utils::command::BotCommands,
};
use tracing::info;

type HandlerResult = Result<(), Box<dyn std::error::Error + Send + Sync>>;

type BotDialogue = Dialogue<State, InMemStorage<State>>;

#[derive(Clone, Default)]
pub enum State {
    #[default]
    Start,
    AwaitingQuestion {
        layout_type: String,
    },
}

#[derive(Clone, Copy)]
enum Layout<'a> {
    ThreeCard,
    CelticCross,
    Single(&'a str),
}

impl<'a> Layout<'a> {
    fn from_code(code: &'a str) -> Self {
        match code {
            "three_card" => Self::ThreeCard,
            "celtic_cross" => Self::CelticCross,
            _ => Self::Single(code),
        }
    }

    fn code(self) -> &'a str {
        match self {
            Self::ThreeCard => "three_card",
            Self::CelticCross => "celtic_cross",
            Self::Single(code) => code,
        }
    }

    fn positions(self) -> &'static [&'static str] {
        match self {
            Self::ThreeCard => &["Прошлое", "Настоящее", "Будущее"],
            Self::CelticCross => &[
                "Ситуация",
                "Препятствие",
                "Основа",
                "Прошлое",
                "Возможность",
                "Будущее",
                "Позиция",
                "Окружение",
                "Надежды/Страхи",
                "Результат",
            ],
            Self::Single(_) => &["Карта"],
        }
    }
}

#[derive(BotCommands, Clone)]
#[command(rename_rule = "lowercase", description = "Доступные команды:")]
enum Command {
    #[command(description = "Начать работу с ботом")]
    Start,
    #[command(description = "Показать помощь")]
    Help,
    #[command(description = "Карта дня")]
    Daily,
    #[command(description = "История раскладов")]
    History,
    #[command(description = "Комплексный расклад")]
    Complex,
}

pub async fn run_bot(config: Config, pool: DbPool) -> HandlerResult {
    info!("Starting Telegram bot...");

    let bot = Bot::new(&config.telegram.token);

    // Set bot commands
    bot.set_my_commands(Command::bot_commands()).await?;

    let handler = schema();

    Dispatcher::builder(bot, handler)
        .dependencies(dptree::deps![InMemStorage::<State>::new(), pool])
        .enable_ctrlc_handler()
        .build()
        .dispatch()
        .await;

    Ok(())
}

fn schema() -> UpdateHandler<Box<dyn std::error::Error + Send + Sync + 'static>> {
    use dptree::case;

    let command_handler = teloxide::filter_command::<Command, _>()
        .branch(case![Command::Start].endpoint(command_start))
        .branch(case![Command::Help].endpoint(command_help))
        .branch(case![Command::Daily].endpoint(command_daily))
        .branch(case![Command::History].endpoint(command_history))
        .branch(case![Command::Complex].endpoint(command_complex));

    let message_handler = Update::filter_message()
        .branch(command_handler)
        .branch(case![State::AwaitingQuestion { layout_type }].endpoint(process_question));

    let callback_query_handler = Update::filter_callback_query().endpoint(handle_callback);

    dialogue::enter::<Update, InMemStorage<State>, State, _>()
        .branch(message_handler)
        .branch(callback_query_handler)
}

async fn command_start(bot: Bot, msg: Message, pool: DbPool) -> HandlerResult {
    if let Some(user) = msg.from.as_ref() {
        // Create or get user
        database::get_or_create_user(
            &pool,
            user.id.0 as i64,
            user.username.clone(),
            Some(user.first_name.clone()),
            user.last_name.clone(),
        )
        .await?;

        let mut text = database::get_text(&pool, "welcome")
            .await?
            .unwrap_or_else(|| "Привет! Я Валерия, твой персональный таролог. Прежде чем мы начнем, я хотела бы узнать тебя получше. Как тебя зовут?".to_string());
        if !text.contains("👋") && !text.contains("✨") {
            text = format!("👋✨ {}", text);
        }
        bot.send_message(msg.chat.id, text).await?;
    } else {
        bot.send_message(
            msg.chat.id,
            "Ошибка: команда /start должна быть отправлена от пользователя.",
        )
        .await?;
    }
    Ok(())
}

async fn command_help(bot: Bot, msg: Message, pool: DbPool) -> HandlerResult {
    let text = database::get_text(&pool, "help").await?.unwrap_or_else(|| {
        "Доступные команды:\n\
             /start - Начать работу\n\
             /daily - Карта дня\n\
             /history - История раскладов\n\
             /complex - Комплексный расклад"
            .to_string()
    });
    bot.send_message(msg.chat.id, text).await?;
    Ok(())
}

async fn command_daily(
    bot: Bot,
    msg: Message,
    pool: DbPool,
    _dialogue: BotDialogue,
) -> HandlerResult {
    if let Some(user) = msg.from.as_ref() {
        // Get or create user
        let db_user = database::get_or_create_user(
            &pool,
            user.id.0 as i64,
            user.username.clone(),
            Some(user.first_name.clone()),
            user.last_name.clone(),
        )
        .await?;

        // Check if can do daily reading
        let can_read = database::can_do_daily_reading(&pool, db_user.id).await?;

        if !can_read {
            let text = database::get_text(&pool, "daily_already_done")
                .await?
                .unwrap_or_else(|| "Вы уже получили карту дня. Приходите завтра!".to_string());
            bot.send_message(msg.chat.id, text).await?;
            return Ok(());
        }

        // Get random card
        let cards = database::get_all_cards(&pool).await?;
        let selected_card = cards.choose(&mut rand::rng());
        if let Some(card) = selected_card {
            let is_reversed = rand::random::<bool>();

            // Create reading
            let reading =
                database::create_reading(&pool, db_user.id, "daily".to_string(), None).await?;
            database::add_card_to_reading(
                &pool,
                reading.id,
                card.id,
                Some("daily".to_string()),
                is_reversed,
            )
            .await?;
            database::update_daily_reading(&pool, db_user.id).await?;

            let meaning = if is_reversed {
                card.reversed_meaning
                    .as_deref()
                    .unwrap_or("Перевернутое значение не указано")
            } else {
                card.upright_meaning
                    .as_deref()
                    .unwrap_or("Прямое значение не указано")
            };

            let orientation = if is_reversed {
                "перевернутая"
            } else {
                "прямая"
            };
            let text = format!(
                "🔮 Карта дня: {} ({})\n\n{}",
                card.name, orientation, meaning
            );

            bot.send_message(msg.chat.id, text).await?;
        } else {
            bot.send_message(msg.chat.id, "Ошибка: нет доступных карт.")
                .await?;
        }
    } else {
        bot.send_message(
            msg.chat.id,
            "Ошибка: команда /daily должна быть отправлена от пользователя.",
        )
        .await?;
    }
    Ok(())
}

async fn command_history(bot: Bot, msg: Message, pool: DbPool) -> HandlerResult {
    if let Some(user) = msg.from.as_ref() {
        // Get user
        let db_user = database::get_or_create_user(
            &pool,
            user.id.0 as i64,
            user.username.clone(),
            Some(user.first_name.clone()),
            user.last_name.clone(),
        )
        .await?;

        // Get readings
        let readings = database::get_user_readings(&pool, db_user.id, 10).await?;

        if readings.is_empty() {
            bot.send_message(msg.chat.id, "У вас пока нет раскладов.")
                .await?;
            return Ok(());
        }

        let mut text = "📜 Ваши последние расклады:\n\n".to_string();
        for reading in readings {
            text.push_str(&format!(
                "• {} - {}\n",
                reading.layout_type,
                reading.timestamp.format("%d.%m.%Y %H:%M")
            ));
        }

        bot.send_message(msg.chat.id, text).await?;
    } else {
        bot.send_message(
            msg.chat.id,
            "Ошибка: команда /history должна быть отправлена от пользователя.",
        )
        .await?;
    }
    Ok(())
}

async fn command_complex(bot: Bot, msg: Message, _dialogue: BotDialogue) -> HandlerResult {
    let keyboard = InlineKeyboardMarkup::new(vec![
        vec![InlineKeyboardButton::callback(
            "Расклад на три карты",
            "layout_three",
        )],
        vec![InlineKeyboardButton::callback(
            "Кельтский крест",
            "layout_celtic",
        )],
        vec![InlineKeyboardButton::callback("Отмена", "cancel")],
    ]);

    bot.send_message(msg.chat.id, "Выберите тип расклада:")
        .reply_markup(keyboard)
        .await?;
    Ok(())
}

async fn handle_callback(
    bot: Bot,
    q: CallbackQuery,
    _pool: DbPool,
    dialogue: BotDialogue,
) -> HandlerResult {
    if let Some(data) = &q.data {
        match data.as_str() {
            "layout_three" => {
                dialogue
                    .update(State::AwaitingQuestion {
                        layout_type: Layout::ThreeCard.code().to_string(),
                    })
                    .await?;

                if let Some(MaybeInaccessibleMessage::Regular(msg)) = q.message {
                    bot.edit_message_text(msg.chat.id, msg.id, "Задайте ваш вопрос для расклада:")
                        .await?;
                }
            }
            "layout_celtic" => {
                dialogue
                    .update(State::AwaitingQuestion {
                        layout_type: Layout::CelticCross.code().to_string(),
                    })
                    .await?;

                if let Some(MaybeInaccessibleMessage::Regular(msg)) = q.message {
                    bot.edit_message_text(msg.chat.id, msg.id, "Задайте ваш вопрос для расклада:")
                        .await?;
                }
            }
            "cancel" => {
                dialogue.reset().await?;
                if let Some(MaybeInaccessibleMessage::Regular(msg)) = q.message {
                    bot.edit_message_text(msg.chat.id, msg.id, "Отменено.")
                        .await?;
                }
            }
            _ => {}
        }
    }

    bot.answer_callback_query(q.id).await?;
    Ok(())
}

async fn process_question(
    bot: Bot,
    msg: Message,
    pool: DbPool,
    dialogue: BotDialogue,
    layout_type: String,
) -> HandlerResult {
    if let Some(user) = msg.from.as_ref() {
        let question = msg.text().unwrap_or("");
        let layout = Layout::from_code(&layout_type);

        // Get or create user
        let db_user = database::get_or_create_user(
            &pool,
            user.id.0 as i64,
            user.username.clone(),
            Some(user.first_name.clone()),
            user.last_name.clone(),
        )
        .await?;

        // Create reading
        let reading = database::create_reading(
            &pool,
            db_user.id,
            layout.code().to_string(),
            Some(question.to_string()),
        )
        .await?;

        // Get cards
        let all_cards = database::get_all_cards(&pool).await?;
        let positions = layout.positions();

        let selected_cards: Vec<_> = all_cards
            .sample(&mut rand::rng(), positions.len())
            .collect();

        let mut response = format!("🔮 Расклад: {}\nВопрос: {}\n\n", layout.code(), question);

        for (i, card) in selected_cards.iter().enumerate() {
            let is_reversed = rand::random::<bool>();
            let position = positions.get(i).map(|s| s.to_string());

            database::add_card_to_reading(
                &pool,
                reading.id,
                card.id,
                position.clone(),
                is_reversed,
            )
            .await?;

            let meaning = if is_reversed {
                card.reversed_meaning
                    .as_deref()
                    .unwrap_or("Перевернутое значение не указано")
            } else {
                card.upright_meaning
                    .as_deref()
                    .unwrap_or("Прямое значение не указано")
            };

            let orientation = if is_reversed {
                "перевернутая"
            } else {
                "прямая"
            };
            response.push_str(&format!(
                "{}: {} ({})\n{}\n\n",
                position.unwrap_or_else(|| "Позиция".to_string()),
                card.name,
                orientation,
                meaning
            ));
        }

        bot.send_message(msg.chat.id, response).await?;
        dialogue.reset().await?;
    } else {
        bot.send_message(
            msg.chat.id,
            "Ошибка: расклад можно получить только от пользователя.",
        )
        .await?;
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn daily_handler_future_can_be_sent_between_threads() {
        fn assert_send_future<F: std::future::Future + Send>(
            _handler: fn(Bot, Message, DbPool, BotDialogue) -> F,
        ) {
        }

        assert_send_future(command_daily);
    }
}
