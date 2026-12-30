use serde::Deserialize;
use std::env;

#[derive(Debug, Clone, Deserialize)]
pub struct Config {
    pub general: GeneralConfig,
    pub telegram: TelegramConfig,
    pub database: DatabaseConfig,
    pub openai: OpenAIConfig,
    pub web: WebConfig,
    pub aws: AWSConfig,
}

#[derive(Debug, Clone, Deserialize)]
pub struct GeneralConfig {
    pub debug: bool,
    pub environment: String,
    pub tarot_cards_file: String,
    pub default_bot_texts_file: String,
}

#[derive(Debug, Clone, Deserialize)]
pub struct TelegramConfig {
    pub token: String,
    pub webhook_url: Option<String>,
    pub use_webhook: bool,
}

#[derive(Debug, Clone, Deserialize)]
pub struct DatabaseConfig {
    pub database_url: String,
    pub use_postgresql: bool,
    pub pool_size: u32,
    pub max_overflow: u32,
    pub pool_timeout: u64,
    pub pool_recycle: u64,
    pub echo: bool,
}

#[derive(Debug, Clone, Deserialize)]
pub struct OpenAIConfig {
    pub api_key: Option<String>,
    pub model: String,
    pub max_tokens: u32,
    pub temperature: f32,
}

#[derive(Debug, Clone, Deserialize)]
pub struct WebConfig {
    pub host: String,
    pub port: u16,
    pub fastapi_port: u16,
}

#[derive(Debug, Clone, Deserialize)]
pub struct AWSConfig {
    pub s3_bucket_name: String,
    pub use_s3_for_images: bool,
    pub s3_images_prefix: String,
}

impl Config {
    pub fn from_env() -> anyhow::Result<Self> {
        // Load .env file if present
        dotenvy::dotenv().ok();

        Ok(Config {
            general: GeneralConfig {
                debug: parse_bool(&env::var("DEBUG").unwrap_or_else(|_| "false".to_string())),
                environment: env::var("ENVIRONMENT").unwrap_or_else(|_| "prod".to_string()),
                tarot_cards_file: env::var("TAROT_CARDS_FILE")
                    .unwrap_or_else(|_| "tarot_cards.json".to_string()),
                default_bot_texts_file: env::var("DEFAULT_BOT_TEXTS_FILE")
                    .unwrap_or_else(|_| "default_bot_texts.json".to_string()),
            },
            telegram: TelegramConfig {
                token: env::var("TELEGRAM_TOKEN")
                    .expect("TELEGRAM_TOKEN must be set in environment"),
                webhook_url: env::var("BOT_WEBHOOK_URL").ok(),
                use_webhook: parse_bool(&env::var("USE_WEBHOOK").unwrap_or_else(|_| "false".to_string())),
            },
            database: DatabaseConfig {
                database_url: env::var("DATABASE_URL").unwrap_or_else(|_| {
                    "postgresql://tarobot:Xbmeq1ZW2OK5Nz9KckdFtAsWVgGy55cb@138.201.250.178:5432/tarobot".to_string()
                }),
                use_postgresql: parse_bool(&env::var("USE_POSTGRESQL").unwrap_or_else(|_| "true".to_string())),
                pool_size: env::var("DB_POOL_SIZE")
                    .unwrap_or_else(|_| "10".to_string())
                    .parse()
                    .unwrap_or(10),
                max_overflow: env::var("DB_MAX_OVERFLOW")
                    .unwrap_or_else(|_| "20".to_string())
                    .parse()
                    .unwrap_or(20),
                pool_timeout: env::var("DB_POOL_TIMEOUT")
                    .unwrap_or_else(|_| "30".to_string())
                    .parse()
                    .unwrap_or(30),
                pool_recycle: env::var("DB_POOL_RECYCLE")
                    .unwrap_or_else(|_| "1800".to_string())
                    .parse()
                    .unwrap_or(1800),
                echo: parse_bool(&env::var("SQLALCHEMY_ECHO").unwrap_or_else(|_| "false".to_string())),
            },
            openai: OpenAIConfig {
                api_key: env::var("OPENAI_API_KEY").ok(),
                model: env::var("OPENAI_MODEL").unwrap_or_else(|_| "gpt-4".to_string()),
                max_tokens: env::var("OPENAI_MAX_TOKENS")
                    .unwrap_or_else(|_| "500".to_string())
                    .parse()
                    .unwrap_or(500),
                temperature: env::var("OPENAI_TEMPERATURE")
                    .unwrap_or_else(|_| "0.7".to_string())
                    .parse()
                    .unwrap_or(0.7),
            },
            web: WebConfig {
                host: env::var("WEB_HOST").unwrap_or_else(|_| "0.0.0.0".to_string()),
                port: env::var("WEB_PORT")
                    .unwrap_or_else(|_| "5000".to_string())
                    .parse()
                    .unwrap_or(5000),
                fastapi_port: env::var("FASTAPI_PORT")
                    .unwrap_or_else(|_| "8000".to_string())
                    .parse()
                    .unwrap_or(8000),
            },
            aws: AWSConfig {
                s3_bucket_name: env::var("S3_BUCKET_NAME").unwrap_or_default(),
                use_s3_for_images: parse_bool(&env::var("USE_S3_FOR_IMAGES").unwrap_or_else(|_| "false".to_string())),
                s3_images_prefix: env::var("S3_IMAGES_PREFIX")
                    .unwrap_or_else(|_| "images/".to_string()),
            },
        })
    }
}

fn parse_bool(value: &str) -> bool {
    matches!(
        value.to_lowercase().as_str(),
        "true" | "t" | "1" | "yes" | "y"
    )
}
