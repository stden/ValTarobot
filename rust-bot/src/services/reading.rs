use crate::database::models::{Reading, ReadingCard};
use crate::error::*;
use chrono::Utc;
use sqlx::PgPool;
use uuid::Uuid;

#[derive(Clone, Copy)]
pub enum ReadingLayout {
    Daily,
    Single,
    Three,
    CelticCross,
}

impl ReadingLayout {
    pub fn from_code(code: &str) -> Option<Self> {
        match code {
            "daily" => Some(Self::Daily),
            "single" => Some(Self::Single),
            "three" => Some(Self::Three),
            "celtic_cross" => Some(Self::CelticCross),
            _ => None,
        }
    }

    pub fn title(self) -> &'static str {
        match self {
            Self::Daily => "Карта дня",
            Self::Single => "1 карта",
            Self::Three => "3 карты",
            Self::CelticCross => "Кельтский крест",
        }
    }
}

impl AsRef<str> for ReadingLayout {
    fn as_ref(&self) -> &str {
        match self {
            Self::Daily => "daily",
            Self::Single => "single",
            Self::Three => "three",
            Self::CelticCross => "celtic_cross",
        }
    }
}

/// Service for managing tarot readings
pub struct ReadingService {
    pool: PgPool,
}

impl ReadingService {
    pub fn new(pool: PgPool) -> Self {
        Self { pool }
    }

    /// Create a new reading with cards
    ///
    /// # Arguments
    /// * `telegram_id` - User's telegram ID
    /// * `layout` - Typed layout or an existing layout code
    /// * `question` - Optional user question
    /// * `cards` - Vec of (card_id, position, is_reversed)
    pub async fn create_reading(
        &self,
        telegram_id: i64,
        layout: impl AsRef<str>,
        question: Option<&str>,
        cards: Vec<(i32, &str, bool)>,
    ) -> BotResult<Reading> {
        let reading_id = Uuid::new_v4().to_string();
        let layout_type = layout.as_ref();

        tracing::debug!(
            "Creating reading {} for user {} with layout {}",
            reading_id,
            telegram_id,
            layout_type
        );

        // Start transaction
        let mut tx = self.pool.begin().await?;

        // Get user_id from telegram_id
        let user_id: i32 = sqlx::query_scalar("SELECT id FROM users WHERE telegram_id = $1")
            .bind(telegram_id)
            .fetch_one(&mut *tx)
            .await?;

        // Create reading
        sqlx::query(
            "INSERT INTO readings (reading_id, user_id, layout_type, created_at, question)
             VALUES ($1, $2, $3, $4, $5)",
        )
        .bind(&reading_id)
        .bind(user_id)
        .bind(layout_type)
        .bind(Utc::now())
        .bind(question)
        .execute(&mut *tx)
        .await?;

        // Insert reading cards (card_id is varchar in DB, need to lookup card_id string)
        let cards_count = cards.len();
        for (idx, (card_id_int, position, is_reversed)) in cards.iter().enumerate() {
            // Get card_id string from cards table
            let card_id_str: String = sqlx::query_scalar("SELECT card_id FROM cards WHERE id = $1")
                .bind(card_id_int)
                .fetch_one(&mut *tx)
                .await?;

            sqlx::query(
                "INSERT INTO reading_cards (reading_id, card_id, position, position_order, is_reversed)
                 VALUES ($1, $2, $3, $4, $5)",
            )
            .bind(&reading_id)
            .bind(&card_id_str)
            .bind(position)
            .bind(idx as i32)
            .bind(is_reversed)
            .execute(&mut *tx)
            .await?;
        }

        // Commit transaction
        tx.commit().await?;

        tracing::info!("Created reading {} with {} cards", reading_id, cards_count);

        // Return a constructed Reading (not from RETURNING to avoid model mismatch)
        Ok(Reading {
            reading_id,
            telegram_id,
            layout_type: layout_type.to_string(),
            timestamp: Utc::now(),
            question: question.map(|s| s.to_string()),
            interpretation: None,
        })
    }

    /// Get user's recent readings
    pub async fn get_user_readings(&self, telegram_id: i64, limit: i64) -> BotResult<Vec<Reading>> {
        let readings = sqlx::query_as::<_, Reading>(
            "SELECT r.reading_id, u.telegram_id, r.layout_type, r.created_at, r.question, r.interpretation
             FROM readings r
             JOIN users u ON r.user_id = u.id
             WHERE u.telegram_id = $1
             ORDER BY r.created_at DESC
             LIMIT $2",
        )
        .bind(telegram_id)
        .bind(limit)
        .fetch_all(&self.pool)
        .await?;

        tracing::debug!(
            "Fetched {} readings for user {}",
            readings.len(),
            telegram_id
        );

        Ok(readings)
    }

    /// Get a specific reading with its cards
    pub async fn get_reading_with_cards(
        &self,
        reading_id: &str,
    ) -> BotResult<(Reading, Vec<ReadingCard>)> {
        let reading = sqlx::query_as::<_, Reading>(
            "SELECT r.reading_id, u.telegram_id, r.layout_type, r.created_at, r.question, r.interpretation
             FROM readings r
             JOIN users u ON r.user_id = u.id
             WHERE r.reading_id = $1",
        )
        .bind(reading_id)
        .fetch_one(&self.pool)
        .await
        .map_err(|_| BotError::ReadingNotFound(reading_id.to_string()))?;

        let cards = sqlx::query_as::<_, ReadingCard>(
            "SELECT reading_id, card_id, position, is_reversed
             FROM reading_cards
             WHERE reading_id = $1
             ORDER BY position",
        )
        .bind(reading_id)
        .fetch_all(&self.pool)
        .await?;

        tracing::debug!("Fetched reading {} with {} cards", reading_id, cards.len());

        Ok((reading, cards))
    }

    /// Update reading interpretation
    #[allow(dead_code)] // Future use - for updating interpretations later
    pub async fn update_interpretation(
        &self,
        reading_id: &str,
        interpretation: &str,
    ) -> BotResult<()> {
        sqlx::query("UPDATE readings SET interpretation = $1 WHERE reading_id = $2")
            .bind(interpretation)
            .bind(reading_id)
            .execute(&self.pool)
            .await?;

        tracing::debug!("Updated interpretation for reading {}", reading_id);
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[sqlx::test]
    async fn test_create_reading(pool: PgPool) -> sqlx::Result<()> {
        let service = ReadingService::new(pool);

        // Create a test reading
        let reading = service
            .create_reading(
                123456789,
                ReadingLayout::Daily,
                None,
                vec![(1, "single", false)],
            )
            .await
            .unwrap();

        assert!(!reading.reading_id.is_empty());
        assert_eq!(reading.telegram_id, 123456789);
        assert_eq!(reading.layout_type, "daily");

        Ok(())
    }

    #[sqlx::test]
    async fn test_get_user_readings(pool: PgPool) -> sqlx::Result<()> {
        let service = ReadingService::new(pool);
        let telegram_id = 987654321;

        // Create two readings
        service
            .create_reading(
                telegram_id,
                ReadingLayout::Daily,
                None,
                vec![(1, "single", false)],
            )
            .await
            .unwrap();
        service
            .create_reading(
                telegram_id,
                ReadingLayout::Single,
                None,
                vec![(2, "single", true)],
            )
            .await
            .unwrap();

        // Fetch readings
        let readings = service.get_user_readings(telegram_id, 10).await.unwrap();

        assert!(readings.len() >= 2);
        assert_eq!(readings[0].telegram_id, telegram_id);

        Ok(())
    }
}
