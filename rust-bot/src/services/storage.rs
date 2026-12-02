use crate::database::models::{BotText, Button};
use crate::error::{BotError, BotResult};
use sqlx::PgPool;
use std::collections::HashMap;

/// Get bot text by key
pub async fn get_text(pool: &PgPool, key: &str) -> BotResult<String> {
    let text =
        sqlx::query_as::<_, BotText>("SELECT key, text, description FROM bot_texts WHERE key = $1")
            .bind(key)
            .fetch_optional(pool)
            .await?
            .ok_or_else(|| BotError::TextNotFound(key.to_string()))?;

    Ok(text.text)
}

/// Get bot text with variable substitution
/// Variables should be in format {var_name} in the text
pub async fn get_text_with_vars(
    pool: &PgPool,
    key: &str,
    vars: HashMap<&str, &str>,
) -> BotResult<String> {
    let mut text = get_text(pool, key).await?;

    // Replace variables in format {var_name}
    for (var_name, var_value) in vars {
        text = text.replace(&format!("{{{}}}", var_name), var_value);
    }

    Ok(text)
}

/// Get button text if button is visible
pub async fn get_button_text(pool: &PgPool, button_id: &str) -> BotResult<Option<String>> {
    let button = sqlx::query_as::<_, Button>(
        "SELECT id, key, text, callback_data, url, is_visible, \"order\", parent_menu, required_premium, created_at, updated_at FROM buttons WHERE key = $1 AND is_visible = true",
    )
    .bind(button_id)
    .fetch_optional(pool)
    .await?;

    Ok(button.map(|b| b.text))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[sqlx::test]
    async fn test_get_text(pool: PgPool) {
        // Insert test text
        sqlx::query("INSERT INTO bot_texts (key, text) VALUES ($1, $2)")
            .bind("test_key")
            .bind("Test text")
            .execute(&pool)
            .await
            .unwrap();

        let text = get_text(&pool, "test_key").await.unwrap();
        assert_eq!(text, "Test text");
    }

    #[sqlx::test]
    async fn test_get_text_with_vars(pool: PgPool) {
        // Insert test text with variables
        sqlx::query("INSERT INTO bot_texts (key, text) VALUES ($1, $2)")
            .bind("greeting")
            .bind("Hello, {name}! Welcome to {app}.")
            .execute(&pool)
            .await
            .unwrap();

        let mut vars = HashMap::new();
        vars.insert("name", "Alice");
        vars.insert("app", "ValTarobot");

        let text = get_text_with_vars(&pool, "greeting", vars).await.unwrap();
        assert_eq!(text, "Hello, Alice! Welcome to ValTarobot.");
    }

    #[sqlx::test]
    async fn test_get_button_text(pool: PgPool) {
        // Insert visible button
        sqlx::query(
            "INSERT INTO buttons (button_id, text, category, is_visible) VALUES ($1, $2, $3, $4)",
        )
        .bind("test_btn")
        .bind("Test Button")
        .bind("test")
        .bind(true)
        .execute(&pool)
        .await
        .unwrap();

        let text = get_button_text(&pool, "test_btn").await.unwrap();
        assert_eq!(text, Some("Test Button".to_string()));
    }
}
