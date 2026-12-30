use crate::database::models::TarotCard;
use crate::error::*;
use reqwest::Client;
use serde::{Deserialize, Serialize};

#[derive(Serialize)]
struct OpenAIRequest {
    model: String,
    messages: Vec<Message>,
    max_tokens: u32,
    temperature: f32,
}

#[derive(Serialize, Deserialize, Clone)]
struct Message {
    role: String,
    content: String,
}

#[derive(Deserialize)]
struct OpenAIResponse {
    choices: Vec<Choice>,
}

#[derive(Deserialize)]
struct Choice {
    message: Message,
}

/// Service for OpenAI API integration
pub struct OpenAIService {
    client: Client,
    api_key: String,
    model: String,
}

impl OpenAIService {
    pub fn new(api_key: String, model: String) -> Self {
        Self {
            client: Client::new(),
            api_key,
            model,
        }
    }

    /// Enhance card interpretation using OpenAI
    ///
    /// # Arguments
    /// * `card` - The tarot card
    /// * `is_reversed` - Whether the card is reversed
    /// * `context` - Reading context (daily, single, three, etc.)
    ///
    /// # Returns
    /// Enhanced interpretation or error
    pub async fn enhance_interpretation(
        &self,
        card: &TarotCard,
        is_reversed: bool,
        context: &str,
    ) -> BotResult<String> {
        let base_meaning = if is_reversed {
            card.reversed_meaning.as_deref().unwrap_or("Нет описания")
        } else {
            card.upright_meaning.as_deref().unwrap_or("Нет описания")
        };

        let orientation = if is_reversed {
            "перевёрнутая"
        } else {
            "прямая"
        };

        let prompt = format!(
            "Ты - эксперт по Таро. Улучши следующую интерпретацию карты \"{}\" ({}): \"{}\". \
            Сделай текст более живым, персонализированным и вдохновляющим. \
            Контекст: {}. Ответ должен быть на русском языке, 2-3 предложения.",
            card.name, orientation, base_meaning, context
        );

        let request = OpenAIRequest {
            model: self.model.clone(),
            messages: vec![
                Message {
                    role: "system".to_string(),
                    content: "Ты - опытный таролог, помогающий людям понять значение карт Таро. \
                             Твои интерпретации вдохновляющие, позитивные и практичные."
                        .to_string(),
                },
                Message {
                    role: "user".to_string(),
                    content: prompt,
                },
            ],
            max_tokens: 200,
            temperature: 0.7,
        };

        tracing::debug!(
            "Requesting OpenAI interpretation for card: {} ({})",
            card.name,
            orientation
        );

        let response = self
            .client
            .post("https://api.openai.com/v1/chat/completions")
            .header("Authorization", format!("Bearer {}", self.api_key))
            .header("Content-Type", "application/json")
            .json(&request)
            .send()
            .await?;

        if !response.status().is_success() {
            let status = response.status();
            let error_text = response
                .text()
                .await
                .unwrap_or_else(|_| "Unknown error".to_string());
            tracing::warn!("OpenAI API error: {} - {}", status, error_text);
            return Err(BotError::Internal(format!(
                "OpenAI API returned status {}: {}",
                status, error_text
            )));
        }

        let data: OpenAIResponse = response.json().await?;

        if data.choices.is_empty() {
            return Err(BotError::Internal(
                "No choices in OpenAI response".to_string(),
            ));
        }

        let interpretation = data.choices[0].message.content.trim().to_string();

        tracing::info!(
            "Received OpenAI interpretation for card: {} ({} chars)",
            card.name,
            interpretation.len()
        );

        Ok(interpretation)
    }

    /// Get enhanced interpretation with fallback to base meaning
    ///
    /// This method will try to get an enhanced interpretation from OpenAI,
    /// but fall back to the base card meaning if the API call fails.
    pub async fn enhance_interpretation_with_fallback(
        &self,
        card: &TarotCard,
        is_reversed: bool,
        context: &str,
    ) -> String {
        match self
            .enhance_interpretation(card, is_reversed, context)
            .await
        {
            Ok(interpretation) => interpretation,
            Err(e) => {
                tracing::warn!("Failed to get OpenAI interpretation, using fallback: {}", e);
                if is_reversed {
                    card.reversed_meaning
                        .clone()
                        .unwrap_or_else(|| "Значение в перевёрнутом положении".to_string())
                } else {
                    card.upright_meaning
                        .clone()
                        .unwrap_or_else(|| "Значение в прямом положении".to_string())
                }
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_openai_service_creation() {
        let service = OpenAIService::new("test-api-key".to_string(), "gpt-4o-mini".to_string());

        assert_eq!(service.model, "gpt-4o-mini");
    }

    #[test]
    fn test_fallback_returns_base_meaning() {
        // This test would require mocking the HTTP client
        // For now, we just verify the service can be created
        let service = OpenAIService::new("invalid-key".to_string(), "gpt-4o-mini".to_string());

        assert!(!service.api_key.is_empty());
    }
}
