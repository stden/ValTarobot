use crate::database::models::User;
use crate::error::{BotError, BotResult};
use chrono::Utc;
use sqlx::PgPool;
use tracing::{error, info};

/// Register a new user or update existing user info
pub async fn register_user(
    pool: &PgPool,
    telegram_id: i64,
    username: Option<&str>,
    first_name: Option<&str>,
    last_name: Option<&str>,
) -> BotResult<User> {
    let result = sqlx::query_as::<_, User>(
        r#"
        INSERT INTO users (telegram_id, username, first_name, last_name, created_at, onboarding_completed)
        VALUES ($1, $2, $3, $4, $5, $6)
        ON CONFLICT (telegram_id)
        DO UPDATE SET
            username = EXCLUDED.username,
            first_name = EXCLUDED.first_name,
            last_name = EXCLUDED.last_name
        RETURNING *
        "#
    )
    .bind(telegram_id)
    .bind(username)
    .bind(first_name)
    .bind(last_name)
    .bind(Utc::now())
    .bind(false)
    .fetch_one(pool)
    .await;

    match result {
        Ok(user) => {
            info!("User registered/updated: {}", telegram_id);
            Ok(user)
        }
        Err(e) => {
            error!("Failed to register user {}: {}", telegram_id, e);
            Err(BotError::Database(e))
        }
    }
}

/// Get user by telegram_id
pub async fn get_user(pool: &PgPool, telegram_id: i64) -> BotResult<User> {
    sqlx::query_as::<_, User>(
        "SELECT telegram_id, username, first_name, last_name, display_name, gender,
                created_at, last_daily_reading, onboarding_completed
         FROM users WHERE telegram_id = $1"
    )
        .bind(telegram_id)
        .fetch_optional(pool)
        .await?
        .ok_or(BotError::UserNotFound(telegram_id))
}

/// Complete user onboarding with display name and gender
pub async fn complete_onboarding(
    pool: &PgPool,
    telegram_id: i64,
    display_name: &str,
    gender: &str,
) -> BotResult<()> {
    sqlx::query(
        r#"
        UPDATE users
        SET display_name = $1, gender = $2, onboarding_completed = true
        WHERE telegram_id = $3
        "#,
    )
    .bind(display_name)
    .bind(gender)
    .bind(telegram_id)
    .execute(pool)
    .await?;

    info!("Onboarding completed for user {}", telegram_id);
    Ok(())
}

/// Update user's last reading date (for daily card restriction)
pub async fn update_last_reading(pool: &PgPool, telegram_id: i64) -> BotResult<()> {
    sqlx::query("UPDATE users SET last_daily_reading = $1 WHERE telegram_id = $2")
        .bind(Utc::now())
        .bind(telegram_id)
        .execute(pool)
        .await?;

    info!("Updated last_daily_reading for user {}", telegram_id);
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[sqlx::test]
    async fn test_register_user(pool: PgPool) {
        let user = register_user(&pool, 99999, Some("test"), Some("Test"), None)
            .await
            .unwrap();

        assert_eq!(user.telegram_id, 99999);
        assert_eq!(user.username.as_deref(), Some("test"));
        assert!(!user.onboarding_completed);
    }

    #[sqlx::test]
    async fn test_complete_onboarding(pool: PgPool) {
        // Register user first
        register_user(&pool, 88888, None, Some("Daily"), None)
            .await
            .unwrap();

        // Complete onboarding
        complete_onboarding(&pool, 88888, "Тестовое Имя", "male")
            .await
            .unwrap();

        // Verify
        let user = get_user(&pool, 88888).await.unwrap();
        assert!(user.onboarding_completed);
        assert_eq!(user.display_name.unwrap(), "Тестовое Имя");
        assert_eq!(user.gender.unwrap(), "male");
    }
}
