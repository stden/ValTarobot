use anyhow::Result;
use tracing::{error, info};
use tracing_subscriber::{layer::SubscriberExt, util::SubscriberInitExt};
use valtarobot::{bot, config::Config, create_pool, initialize_database, web};

#[tokio::main]
async fn main() -> Result<()> {
    // Initialize tracing
    tracing_subscriber::registry()
        .with(
            tracing_subscriber::EnvFilter::try_from_default_env()
                .unwrap_or_else(|_| "valtarobot=info,tower_http=debug".into()),
        )
        .with(tracing_subscriber::fmt::layer())
        .init();

    info!("Starting ValTarobot...");

    // Load configuration
    let config = Config::from_env()?;
    info!("Configuration loaded successfully");

    // Create database pool
    info!("Connecting to database...");
    let pool = create_pool(&config.database).await?;
    info!("Database connection established");

    // Initialize database tables
    info!("Initializing database tables...");
    initialize_database(&pool).await?;
    info!("Database initialized successfully");

    // Clone config and pool for tasks
    let bot_config = config.clone();
    let bot_pool = pool.clone();
    let web_config = config.clone();
    let web_pool = pool.clone();

    // Spawn bot task
    let bot_handle = tokio::spawn(async move {
        info!("Starting Telegram bot...");
        if let Err(e) = bot::run_bot(bot_config, bot_pool).await {
            error!("Bot error: {}", e);
        }
    });

    // Spawn web server task
    let web_handle = tokio::spawn(async move {
        info!(
            "Starting web server on {}:{}...",
            web_config.web.host, web_config.web.fastapi_port
        );
        let app = web::create_app(web_pool, web_config.clone());

        let listener = tokio::net::TcpListener::bind(format!(
            "{}:{}",
            web_config.web.host, web_config.web.fastapi_port
        ))
        .await
        .expect("Failed to bind to address");

        info!(
            "Web server listening on {}:{}",
            web_config.web.host, web_config.web.fastapi_port
        );

        if let Err(e) = axum::serve(listener, app).await {
            error!("Web server error: {}", e);
        }
    });

    // Wait for both tasks
    tokio::select! {
        _ = bot_handle => {
            info!("Bot task finished");
        }
        _ = web_handle => {
            info!("Web server task finished");
        }
        _ = tokio::signal::ctrl_c() => {
            info!("Shutdown signal received");
        }
    }

    info!("ValTarobot shutting down...");
    Ok(())
}
