use crate::config::Config;
use crate::database::{self, DbPool};
use crate::models::*;
use axum::{
    extract::{Path, Query, State},
    http::StatusCode,
    response::{Html, IntoResponse, Json},
    routing::{get, put},
    Router,
};
use serde::{Deserialize, Serialize};
use std::sync::Arc;
use tera::Tera;
use tower_http::{cors::CorsLayer, services::ServeDir, trace::TraceLayer};

pub struct AppState {
    pub pool: DbPool,
    pub config: Config,
    pub templates: Tera,
}

pub fn create_app(pool: DbPool, config: Config) -> Router {
    let mut templates = Tera::new();
    templates
        .load_from_glob("templates/**/*.html")
        .expect("Failed to load templates");

    let state = Arc::new(AppState {
        pool,
        config,
        templates,
    });

    Router::new()
        // API routes
        .route("/api/cards", get(get_cards))
        .route("/api/cards/{id}", get(get_card))
        .route("/api/users", get(get_users))
        .route("/api/users/{id}", get(get_user))
        .route("/api/readings", get(get_readings))
        .route("/api/readings/{id}", get(get_reading))
        .route("/api/bot_texts", get(get_bot_texts))
        .route("/api/bot_texts/{key}", put(update_bot_text))
        .route("/api/buttons", get(get_buttons))
        .route("/api/statistics", get(get_statistics))
        // Admin panel routes
        .route("/", get(admin_index))
        .route("/admin", get(admin_panel))
        // Health check
        .route("/health", get(health_check))
        // Static files
        .nest_service("/static", ServeDir::new("static"))
        .nest_service("/mini-app", ServeDir::new("static/mini-app"))
        // Middleware
        .layer(CorsLayer::permissive())
        .layer(TraceLayer::new_for_http())
        .with_state(state)
}

// Health check endpoint
async fn health_check() -> impl IntoResponse {
    Json(serde_json::json!({
        "status": "ok",
        "service": "valtarobot"
    }))
}

// Admin panel
async fn admin_index(State(_state): State<Arc<AppState>>) -> impl IntoResponse {
    Html(
        std::fs::read_to_string("templates/index.html").unwrap_or_else(|_| {
            "<html><body><h1>ValTarobot Admin Panel</h1></body></html>".to_string()
        }),
    )
}

async fn admin_panel(State(_state): State<Arc<AppState>>) -> impl IntoResponse {
    Html(
        std::fs::read_to_string("admin-panel/index.html")
            .unwrap_or_else(|_| "<html><body><h1>Admin Panel</h1></body></html>".to_string()),
    )
}

// Cards API
async fn get_cards(State(state): State<Arc<AppState>>) -> Result<Json<Vec<Card>>, ApiError> {
    let cards = database::get_all_cards(&state.pool).await?;
    Ok(Json(cards))
}

async fn get_card(
    State(state): State<Arc<AppState>>,
    Path(id): Path<i32>,
) -> Result<Json<Card>, ApiError> {
    let card = database::get_card_by_id(&state.pool, id)
        .await?
        .ok_or(ApiError::NotFound)?;
    Ok(Json(card))
}

// Users API
#[derive(Deserialize)]
struct PaginationParams {
    #[serde(default = "default_limit")]
    limit: i64,
    #[serde(default)]
    offset: i64,
}

fn default_limit() -> i64 {
    50
}

async fn get_users(
    State(state): State<Arc<AppState>>,
    Query(params): Query<PaginationParams>,
) -> Result<Json<Vec<User>>, ApiError> {
    let users = sqlx::query_as::<_, User>(
        "SELECT * FROM users ORDER BY created_at DESC LIMIT $1 OFFSET $2",
    )
    .bind(params.limit)
    .bind(params.offset)
    .fetch_all(&state.pool)
    .await?;
    Ok(Json(users))
}

async fn get_user(
    State(state): State<Arc<AppState>>,
    Path(id): Path<i32>,
) -> Result<Json<User>, ApiError> {
    let user = sqlx::query_as::<_, User>("SELECT * FROM users WHERE id = $1")
        .bind(id)
        .fetch_optional(&state.pool)
        .await?
        .ok_or(ApiError::NotFound)?;
    Ok(Json(user))
}

// Readings API
async fn get_readings(
    State(state): State<Arc<AppState>>,
    Query(params): Query<PaginationParams>,
) -> Result<Json<Vec<Reading>>, ApiError> {
    let readings = sqlx::query_as::<_, Reading>(
        "SELECT * FROM readings ORDER BY timestamp DESC LIMIT $1 OFFSET $2",
    )
    .bind(params.limit)
    .bind(params.offset)
    .fetch_all(&state.pool)
    .await?;
    Ok(Json(readings))
}

async fn get_reading(
    State(state): State<Arc<AppState>>,
    Path(id): Path<String>,
) -> Result<Json<ReadingWithCards>, ApiError> {
    let reading_id = uuid::Uuid::parse_str(&id).map_err(|_| ApiError::BadRequest)?;

    let reading = sqlx::query_as::<_, Reading>("SELECT * FROM readings WHERE id = $1")
        .bind(reading_id)
        .fetch_optional(&state.pool)
        .await?
        .ok_or(ApiError::NotFound)?;

    let cards = sqlx::query_as::<_, ReadingCard>(
        "SELECT * FROM reading_cards WHERE reading_id = $1 ORDER BY id",
    )
    .bind(reading_id)
    .fetch_all(&state.pool)
    .await?;

    Ok(Json(ReadingWithCards { reading, cards }))
}

#[derive(Serialize)]
struct ReadingWithCards {
    reading: Reading,
    cards: Vec<ReadingCard>,
}

// Bot texts API
async fn get_bot_texts(State(state): State<Arc<AppState>>) -> Result<Json<Vec<BotText>>, ApiError> {
    let texts = database::get_all_bot_texts(&state.pool).await?;
    Ok(Json(texts))
}

#[derive(Deserialize)]
struct UpdateTextRequest {
    text: String,
}

async fn update_bot_text(
    State(state): State<Arc<AppState>>,
    Path(key): Path<String>,
    Json(req): Json<UpdateTextRequest>,
) -> Result<StatusCode, ApiError> {
    database::update_bot_text(&state.pool, &key, &req.text).await?;
    Ok(StatusCode::OK)
}

// Buttons API
async fn get_buttons(State(state): State<Arc<AppState>>) -> Result<Json<Vec<Button>>, ApiError> {
    let buttons = database::get_all_buttons(&state.pool).await?;
    Ok(Json(buttons))
}

// Statistics API
#[derive(Serialize)]
struct Statistics {
    total_users: i64,
    total_readings: i64,
    readings_today: i64,
    readings_this_week: i64,
    readings_this_month: i64,
}

async fn get_statistics(State(state): State<Arc<AppState>>) -> Result<Json<Statistics>, ApiError> {
    let total_users: (i64,) = sqlx::query_as("SELECT COUNT(*) FROM users")
        .fetch_one(&state.pool)
        .await?;

    let total_readings: (i64,) = sqlx::query_as("SELECT COUNT(*) FROM readings")
        .fetch_one(&state.pool)
        .await?;

    let readings_today: (i64,) =
        sqlx::query_as("SELECT COUNT(*) FROM readings WHERE timestamp >= CURRENT_DATE")
            .fetch_one(&state.pool)
            .await?;

    let readings_this_week: (i64,) = sqlx::query_as(
        "SELECT COUNT(*) FROM readings WHERE timestamp >= CURRENT_DATE - INTERVAL '7 days'",
    )
    .fetch_one(&state.pool)
    .await?;

    let readings_this_month: (i64,) = sqlx::query_as(
        "SELECT COUNT(*) FROM readings WHERE timestamp >= CURRENT_DATE - INTERVAL '30 days'",
    )
    .fetch_one(&state.pool)
    .await?;

    Ok(Json(Statistics {
        total_users: total_users.0,
        total_readings: total_readings.0,
        readings_today: readings_today.0,
        readings_this_week: readings_this_week.0,
        readings_this_month: readings_this_month.0,
    }))
}

// Error handling
#[derive(Debug)]
enum ApiError {
    Database(sqlx::Error),
    NotFound,
    BadRequest,
    Internal(anyhow::Error),
}

impl From<sqlx::Error> for ApiError {
    fn from(err: sqlx::Error) -> Self {
        ApiError::Database(err)
    }
}

impl From<anyhow::Error> for ApiError {
    fn from(err: anyhow::Error) -> Self {
        ApiError::Internal(err)
    }
}

impl IntoResponse for ApiError {
    fn into_response(self) -> axum::response::Response {
        let (status, message) = match self {
            ApiError::Database(err) => (
                StatusCode::INTERNAL_SERVER_ERROR,
                format!("Database error: {}", err),
            ),
            ApiError::NotFound => (StatusCode::NOT_FOUND, "Resource not found".to_string()),
            ApiError::BadRequest => (StatusCode::BAD_REQUEST, "Bad request".to_string()),
            ApiError::Internal(err) => (
                StatusCode::INTERNAL_SERVER_ERROR,
                format!("Internal error: {}", err),
            ),
        };

        (status, Json(serde_json::json!({ "error": message }))).into_response()
    }
}
