use crate::error::*;
use chrono::Utc;
use sqlx::PgPool;
use uuid::Uuid;

/// Service for logging user messages
#[allow(dead_code)] // Future use - not yet integrated into main handler
pub struct MessageService {
    pool: PgPool,
}

impl MessageService {
    #[allow(dead_code)]
    pub fn new(pool: PgPool) -> Self {
        Self { pool }
    }

    /// Log a message from user
    ///
    /// # Arguments
    /// * `telegram_id` - User's telegram ID
    /// * `message_text` - The message text
    /// * `message_type` - Type of message (command, text, callback, etc.)
    #[allow(dead_code)]
    pub async fn log_message(
        &self,
        telegram_id: i64,
        message_text: &str,
        message_type: &str,
    ) -> BotResult<()> {
        let message_id = Uuid::new_v4().to_string();

        sqlx::query(
            r#"
            INSERT INTO message_logs (id, telegram_id, message_text, message_type, timestamp)
            VALUES ($1, $2, $3, $4, $5)
            "#,
        )
        .bind(&message_id)
        .bind(telegram_id)
        .bind(message_text)
        .bind(message_type)
        .bind(Utc::now())
        .execute(&self.pool)
        .await?;

        tracing::debug!(
            "Logged message from user {}: {} ({})",
            telegram_id,
            message_type,
            message_text.chars().take(50).collect::<String>()
        );

        Ok(())
    }

    /// Get recent messages for a user
    #[allow(dead_code)]
    pub async fn get_user_messages(
        &self,
        telegram_id: i64,
        limit: i64,
    ) -> BotResult<Vec<(String, String, chrono::DateTime<Utc>)>> {
        let messages = sqlx::query_as::<_, (String, String, chrono::DateTime<Utc>)>(
            "SELECT message_text, message_type, timestamp
             FROM message_logs
             WHERE telegram_id = $1
             ORDER BY timestamp DESC
             LIMIT $2",
        )
        .bind(telegram_id)
        .bind(limit)
        .fetch_all(&self.pool)
        .await?;

        tracing::debug!(
            "Fetched {} messages for user {}",
            messages.len(),
            telegram_id
        );

        Ok(messages)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[sqlx::test]
    async fn test_log_message(pool: PgPool) -> sqlx::Result<()> {
        let service = MessageService::new(pool);

        service
            .log_message(123456789, "/start", "command")
            .await
            .unwrap();

        // Verify message was logged
        let messages = service.get_user_messages(123456789, 10).await.unwrap();
        assert!(messages.len() >= 1);

        Ok(())
    }
}
