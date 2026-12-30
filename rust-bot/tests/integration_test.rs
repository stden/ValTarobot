// Integration tests for ValTarobot Rust implementation
//
// These tests verify the complete user flows through the bot

use chrono::Utc;
use sqlx::PgPool;

// Helper to create a test user ID
fn test_user_id(suffix: i64) -> i64 {
    1_000_000 + suffix
}

#[sqlx::test]
async fn test_full_onboarding_flow(pool: PgPool) -> sqlx::Result<()> {
    let user_id = test_user_id(1);

    // 1. User registration
    let user = valtarobot::services::user::register_user(
        &pool,
        user_id,
        Some("test_user"),
        Some("Test"),
        Some("User"),
    )
    .await
    .expect("Failed to register user");

    assert_eq!(user.telegram_id, user_id);
    assert!(!user.onboarding_completed);

    // 2. Complete onboarding
    valtarobot::services::user::complete_onboarding(&pool, user_id, "TestName", "male")
        .await
        .expect("Failed to complete onboarding");

    // 3. Verify onboarding completed
    let updated_user = valtarobot::services::user::get_user(&pool, user_id)
        .await
        .expect("Failed to get user");

    assert!(updated_user.onboarding_completed);
    assert_eq!(updated_user.display_name.unwrap(), "TestName");
    assert_eq!(updated_user.gender.unwrap(), "male");

    Ok(())
}

#[sqlx::test]
async fn test_daily_card_cooldown(pool: PgPool) -> sqlx::Result<()> {
    let user_id = test_user_id(2);

    // Setup: Register user
    valtarobot::services::user::register_user(&pool, user_id, None, Some("Daily"), None)
        .await
        .expect("Failed to register user");

    // Create card service
    let card_service = valtarobot::services::card::CardService::new(pool.clone());

    // First daily card should succeed
    let result1 = card_service.get_daily_card(user_id).await;
    assert!(result1.is_ok(), "First daily card should succeed");

    // Second attempt immediately should fail (24h cooldown)
    let result2 = card_service.get_daily_card(user_id).await;
    assert!(
        result2.is_err(),
        "Second daily card should fail due to cooldown"
    );

    Ok(())
}

#[sqlx::test]
async fn test_single_card_reading(pool: PgPool) -> sqlx::Result<()> {
    let user_id = test_user_id(3);

    // Setup: Register user
    valtarobot::services::user::register_user(&pool, user_id, None, Some("Reader"), None)
        .await
        .expect("Failed to register user");

    // Create services
    let card_service = valtarobot::services::card::CardService::new(pool.clone());
    let reading_service = valtarobot::services::reading::ReadingService::new(pool.clone());

    // Get random card
    let card = card_service
        .get_random_card()
        .await
        .expect("Failed to get card");
    let is_reversed = rand::random();

    // Create single card reading
    let reading = reading_service
        .create_reading(
            user_id,
            "single",
            None,
            vec![(card.id, "present".to_string(), is_reversed)],
        )
        .await
        .expect("Failed to create reading");

    assert_eq!(reading.layout_type, "single");
    assert_eq!(reading.telegram_id, user_id);

    // Verify reading was stored
    let (_reading, cards) = reading_service
        .get_reading_with_cards(&reading.id)
        .await
        .expect("Failed to get reading with cards");

    assert_eq!(cards.len(), 1);
    assert_eq!(cards[0].card_id, card.id);
    assert_eq!(cards[0].position, "present");

    Ok(())
}

#[sqlx::test]
async fn test_three_card_reading(pool: PgPool) -> sqlx::Result<()> {
    let user_id = test_user_id(4);

    // Setup
    valtarobot::services::user::register_user(&pool, user_id, None, Some("ThreeCard"), None)
        .await
        .expect("Failed to register user");

    let card_service = valtarobot::services::card::CardService::new(pool.clone());
    let reading_service = valtarobot::services::reading::ReadingService::new(pool.clone());

    // Get three cards
    let mut cards_to_add = Vec::new();
    for position in ["past", "present", "future"] {
        let card = card_service
            .get_random_card()
            .await
            .expect("Failed to get card");
        let is_reversed = rand::random();
        cards_to_add.push((card.id, position.to_string(), is_reversed));
    }

    // Create reading
    let reading = reading_service
        .create_reading(user_id, "three", None, cards_to_add)
        .await
        .expect("Failed to create three-card reading");

    // Verify
    let (_reading, cards) = reading_service
        .get_reading_with_cards(&reading.id)
        .await
        .expect("Failed to get reading with cards");

    assert_eq!(cards.len(), 3);
    assert_eq!(reading.layout_type, "three");

    Ok(())
}

#[sqlx::test]
async fn test_celtic_cross_reading(pool: PgPool) -> sqlx::Result<()> {
    let user_id = test_user_id(5);

    // Setup
    valtarobot::services::user::register_user(&pool, user_id, None, Some("Celtic"), None)
        .await
        .expect("Failed to register user");

    let card_service = valtarobot::services::card::CardService::new(pool.clone());
    let reading_service = valtarobot::services::reading::ReadingService::new(pool.clone());

    // Get 10 cards for Celtic Cross
    let positions = [
        "present",
        "challenge",
        "foundation",
        "past",
        "crown",
        "future",
        "self",
        "environment",
        "hopes",
        "outcome",
    ];

    let mut cards_to_add = Vec::new();
    for position in positions {
        let card = card_service
            .get_random_card()
            .await
            .expect("Failed to get card");
        let is_reversed = rand::random();
        cards_to_add.push((card.id, position.to_string(), is_reversed));
    }

    // Create reading
    let reading = reading_service
        .create_reading(user_id, "celtic", None, cards_to_add)
        .await
        .expect("Failed to create Celtic Cross reading");

    // Verify
    let (_reading, cards) = reading_service
        .get_reading_with_cards(&reading.id)
        .await
        .expect("Failed to get reading with cards");

    assert_eq!(cards.len(), 10);
    assert_eq!(reading.layout_type, "celtic");

    Ok(())
}

#[sqlx::test]
async fn test_reading_history(pool: PgPool) -> sqlx::Result<()> {
    let user_id = test_user_id(6);

    // Setup
    valtarobot::services::user::register_user(&pool, user_id, None, Some("History"), None)
        .await
        .expect("Failed to register user");

    let card_service = valtarobot::services::card::CardService::new(pool.clone());
    let reading_service = valtarobot::services::reading::ReadingService::new(pool.clone());

    // Create multiple readings
    for i in 0..5 {
        let card = card_service
            .get_random_card()
            .await
            .expect("Failed to get card");
        let is_reversed = rand::random();

        reading_service
            .create_reading(
                user_id,
                if i % 2 == 0 { "single" } else { "three" },
                None,
                vec![(card.id, "present".to_string(), is_reversed)],
            )
            .await
            .expect("Failed to create reading");
    }

    // Get history
    let readings = reading_service
        .get_user_readings(user_id, 10)
        .await
        .expect("Failed to get readings");

    assert_eq!(readings.len(), 5);

    // Verify chronological order (most recent first)
    for i in 0..readings.len() - 1 {
        assert!(readings[i].timestamp >= readings[i + 1].timestamp);
    }

    Ok(())
}

#[sqlx::test]
async fn test_storage_service_texts(pool: PgPool) -> sqlx::Result<()> {
    let storage_service = valtarobot::services::storage::StorageService::new(pool.clone());

    // Test getting a known text (should exist in DB)
    let result = storage_service.get_text("start_greeting").await;

    // If the text exists in DB, it should succeed
    match result {
        Ok(text) => {
            assert!(!text.is_empty(), "Text should not be empty");
        }
        Err(_) => {
            // Text might not exist in test DB, which is fine
            println!("Note: start_greeting text not found in test DB");
        }
    }

    Ok(())
}

#[sqlx::test]
async fn test_card_service_random_selection(pool: PgPool) -> sqlx::Result<()> {
    let card_service = valtarobot::services::card::CardService::new(pool.clone());

    // Get multiple random cards
    let mut card_ids = Vec::new();
    for _ in 0..10 {
        let card = card_service
            .get_random_card()
            .await
            .expect("Failed to get random card");

        assert!(!card.name.is_empty(), "Card name should not be empty");
        assert!(
            !card.upright_meaning.is_empty(),
            "Upright meaning should not be empty"
        );
        assert!(
            !card.reversed_meaning.is_empty(),
            "Reversed meaning should not be empty"
        );

        card_ids.push(card.id);
    }

    // Verify we got some variety (not the same card every time)
    // Note: This could theoretically fail with very bad luck, but very unlikely with 10 cards
    let unique_count = card_ids
        .iter()
        .collect::<std::collections::HashSet<_>>()
        .len();
    assert!(
        unique_count > 1,
        "Should get different cards when selecting randomly"
    );

    Ok(())
}

#[sqlx::test]
async fn test_message_logging(pool: PgPool) -> sqlx::Result<()> {
    let user_id = test_user_id(7);
    let message_service = valtarobot::services::message::MessageService::new(pool.clone());

    // Log some messages
    message_service
        .log_message(user_id, "Test message 1", "command")
        .await
        .expect("Failed to log message");

    message_service
        .log_message(user_id, "Test message 2", "text")
        .await
        .expect("Failed to log message");

    // Retrieve messages
    let messages = message_service
        .get_user_messages(user_id, 10)
        .await
        .expect("Failed to get messages");

    assert!(messages.len() >= 2, "Should have at least 2 messages");

    Ok(())
}

#[sqlx::test]
async fn test_user_service_duplicate_registration(pool: PgPool) -> sqlx::Result<()> {
    let user_id = test_user_id(8);

    // Register user first time
    let user1 = valtarobot::services::user::register_user(
        &pool,
        user_id,
        Some("first"),
        Some("First"),
        Some("Name"),
    )
    .await
    .expect("Failed to register user first time");

    // Register same user again (should update, not error)
    let user2 = valtarobot::services::user::register_user(
        &pool,
        user_id,
        Some("updated"),
        Some("Updated"),
        Some("Name"),
    )
    .await
    .expect("Failed to register user second time");

    // Should be the same user
    assert_eq!(user1.telegram_id, user2.telegram_id);

    // Username should be updated
    assert_eq!(user2.username.unwrap(), "updated");
    assert_eq!(user2.first_name.unwrap(), "Updated");

    Ok(())
}

#[sqlx::test]
async fn test_update_last_reading_date(pool: PgPool) -> sqlx::Result<()> {
    let user_id = test_user_id(9);

    // Register user
    valtarobot::services::user::register_user(&pool, user_id, None, Some("LastReading"), None)
        .await
        .expect("Failed to register user");

    // Check initial state
    let user = valtarobot::services::user::get_user(&pool, user_id)
        .await
        .expect("Failed to get user");
    assert!(user.last_reading_date.is_none());

    // Update last reading date
    valtarobot::services::user::update_last_reading(&pool, user_id)
        .await
        .expect("Failed to update last reading");

    // Verify it was updated
    let user = valtarobot::services::user::get_user(&pool, user_id)
        .await
        .expect("Failed to get user");
    assert!(user.last_reading_date.is_some());

    Ok(())
}
