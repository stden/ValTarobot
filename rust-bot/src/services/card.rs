use crate::database::models::TarotCard;
use crate::error::*;
use rand::seq::{IndexedRandom, SliceRandom};
use sqlx::PgPool;

/// Service for managing tarot cards
pub struct CardService {
    pool: PgPool,
}

impl CardService {
    pub fn new(pool: PgPool) -> Self {
        Self { pool }
    }

    /// Get all tarot cards from the database
    pub async fn get_all_cards(&self) -> BotResult<Vec<TarotCard>> {
        let cards = sqlx::query_as::<_, TarotCard>(
            "SELECT id, card_id, name, description, upright_meaning, reversed_meaning, image_url
             FROM cards
             ORDER BY id",
        )
        .fetch_all(&self.pool)
        .await?;

        tracing::debug!("Fetched {} tarot cards from database", cards.len());
        Ok(cards)
    }

    /// Get a single card by ID
    #[allow(dead_code)]
    pub async fn get_card(&self, id: i32) -> BotResult<TarotCard> {
        let card = sqlx::query_as::<_, TarotCard>(
            "SELECT id, card_id, name, description, upright_meaning, reversed_meaning, image_url
             FROM cards
             WHERE id = $1",
        )
        .bind(id)
        .fetch_one(&self.pool)
        .await
        .map_err(|_| BotError::CardNotFound(id))?;

        tracing::debug!("Fetched card: {} (id: {})", card.name, card.id);
        Ok(card)
    }

    /// Get a single card by card_id (VARCHAR key)
    pub async fn get_card_by_key(&self, card_id: &str) -> BotResult<TarotCard> {
        let card = sqlx::query_as::<_, TarotCard>(
            "SELECT id, card_id, name, description, upright_meaning, reversed_meaning, image_url
             FROM cards
             WHERE card_id = $1",
        )
        .bind(card_id)
        .fetch_one(&self.pool)
        .await
        .map_err(|_| BotError::CardNotFound(0))?;

        tracing::debug!("Fetched card by key: {} (card_id: {})", card.name, card_id);
        Ok(card)
    }

    /// Get a random card from the deck
    pub async fn get_random_card(&self) -> BotResult<TarotCard> {
        let cards = self.get_all_cards().await?;

        let card = cards
            .choose(&mut rand::rng())
            .ok_or(BotError::Internal(
                "No cards available in database".to_string(),
            ))?
            .clone();

        tracing::debug!("Selected random card: {} (id: {})", card.name, card.id);
        Ok(card)
    }

    /// Get multiple random unique cards from the deck
    pub async fn get_random_cards(&self, count: usize) -> BotResult<Vec<TarotCard>> {
        let mut cards = self.get_all_cards().await?;

        if cards.len() < count {
            return Err(BotError::Internal(format!(
                "Not enough cards in database. Requested: {}, Available: {}",
                count,
                cards.len()
            )));
        }

        cards.shuffle(&mut rand::rng());
        let selected_cards: Vec<TarotCard> = cards.into_iter().take(count).collect();

        tracing::debug!("Selected {} random cards", selected_cards.len());
        Ok(selected_cards)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[sqlx::test]
    async fn test_get_all_cards(pool: PgPool) -> sqlx::Result<()> {
        let service = CardService::new(pool);
        let cards = service.get_all_cards().await.unwrap();

        // Database should have 78 tarot cards
        assert!(cards.len() > 0, "Should have cards in database");

        Ok(())
    }

    #[sqlx::test]
    async fn test_get_random_card(pool: PgPool) -> sqlx::Result<()> {
        let service = CardService::new(pool);
        let card = service.get_random_card().await.unwrap();

        assert!(card.id > 0);
        assert!(!card.name.is_empty());
        assert!(!card.upright_meaning.is_empty());

        Ok(())
    }

    #[sqlx::test]
    async fn test_get_random_cards_unique(pool: PgPool) -> sqlx::Result<()> {
        let service = CardService::new(pool);
        let cards = service.get_random_cards(3).await.unwrap();

        assert_eq!(cards.len(), 3);

        // Check uniqueness
        let ids: Vec<i32> = cards.iter().map(|c| c.id).collect();
        let unique_ids: std::collections::HashSet<_> = ids.iter().collect();
        assert_eq!(ids.len(), unique_ids.len(), "Cards should be unique");

        Ok(())
    }
}
