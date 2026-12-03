//! OpenAI integration for Tarot card interpretation
//! Using async-openai crate for robust API interaction

use crate::config::OpenAIConfig;
use anyhow::Result;
use async_openai::{
    config::OpenAIConfig as ApiConfig,
    types::chat::{
        ChatCompletionRequestMessage, ChatCompletionRequestSystemMessageArgs,
        ChatCompletionRequestUserMessageArgs, CreateChatCompletionRequestArgs,
    },
    Client,
};

pub struct OpenAIService {
    client: Client<ApiConfig>,
    model: String,
    max_tokens: u32,
    temperature: f32,
}

impl OpenAIService {
    pub fn new(config: OpenAIConfig) -> Self {
        let api_config = ApiConfig::new()
            .with_api_key(config.api_key.unwrap_or_default());
        
        Self {
            client: Client::with_config(api_config),
            model: config.model,
            max_tokens: config.max_tokens,
            temperature: config.temperature,
        }
    }

    /// Generate AI interpretation for tarot card reading
    pub async fn generate_reading_interpretation(
        &self,
        cards: &[String],
        question: &str,
    ) -> Result<String> {
        let system_prompt = "Вы - профессиональный таролог с многолетним опытом.             Давайте глубокие, мудрые и персонализированные толкования раскладов.";

        let user_prompt = format!(
            "Проинтерпретируйте расклад Таро:\n\n             **Вопрос:** {}\n\n             **Карты:** {}\n\n             Дайте подробное толкование, объясняя значение каждой карты              и их взаимосвязь в контексте вопроса.",
            question,
            cards.join(", ")
        );

        let request = CreateChatCompletionRequestArgs::default()
            .model(&self.model)
            .max_tokens(self.max_tokens)
            .temperature(self.temperature)
            .messages(vec![
                ChatCompletionRequestMessage::System(
                    ChatCompletionRequestSystemMessageArgs::default()
                        .content(system_prompt)
                        .build()?
                ),
                ChatCompletionRequestMessage::User(
                    ChatCompletionRequestUserMessageArgs::default()
                        .content(user_prompt)
                        .build()?
                ),
            ])
            .build()?;

        let response = self.client.chat().create(request).await?;
        
        let interpretation = response
            .choices
            .first()
            .and_then(|c| c.message.content.clone())
            .ok_or_else(|| anyhow::anyhow!("No response from OpenAI"))?;

        Ok(interpretation)
    }

    /// Generate daily card interpretation
    pub async fn generate_daily_interpretation(&self, card: &str) -> Result<String> {
        let system_prompt = "Вы - таролог, дающий краткие утренние послания на день.";

        let user_prompt = format!(
            "Карта дня: {}\n\n             Дайте краткое (3-4 предложения) вдохновляющее послание на день.",
            card
        );

        let request = CreateChatCompletionRequestArgs::default()
            .model(&self.model)
            .max_tokens(200_u32)
            .temperature(0.7_f32)
            .messages(vec![
                ChatCompletionRequestMessage::System(
                    ChatCompletionRequestSystemMessageArgs::default()
                        .content(system_prompt)
                        .build()?
                ),
                ChatCompletionRequestMessage::User(
                    ChatCompletionRequestUserMessageArgs::default()
                        .content(user_prompt)
                        .build()?
                ),
            ])
            .build()?;

        let response = self.client.chat().create(request).await?;
        
        response
            .choices
            .first()
            .and_then(|c| c.message.content.clone())
            .ok_or_else(|| anyhow::anyhow!("No response from OpenAI"))
    }
}
