# ValTarobot Codebase Architecture Analysis

## Executive Summary

ValTarobot is a Telegram bot for Tarot readings with a FastAPI backend and PostgreSQL database. The project follows Codev methodology with structured documentation for development. It provides users with tarot readings through various layouts, AI-powered interpretations via OpenAI, and premium features.

**Tech Stack**: Python 3.11+, FastAPI, PostgreSQL, aiogram, Telegram API, OpenAI API, SQLAlchemy, Pydantic

**Repository**: Currently on main branch (clean git status)

---

## 1. Application Architecture

### Entry Points

**Main Application Files:**
- `main.py` (49 lines) - Primary entry point that starts both FastAPI and Telegram bot in separate threads
- `bot.py` (181 lines) - Telegram bot initialization using aiogram 3.22+
- `fastapi_app.py` (1258 lines) - FastAPI backend serving API endpoints and admin interface

### Execution Flow

```
User Input (Telegram)
    ↓
bot.py (aiogram handlers)
    ↓
aiogram_handlers.py (command processing)
    ↓
Services (business logic)
    ↓
Database Layer (PostgreSQL/DynamoDB)
    ↓
Response → User
```

**Parallel Execution**: Bot runs in main thread, FastAPI runs in daemon thread on port 8000/8080

---

## 2. Key Modules and Responsibilities

### Core Components

#### Bot Module (`bot.py`)
- **Initialization**: Async bot setup using aiogram with MemoryStorage FSM
- **Key Functions**:
  - `initialize_bot_database()` - Initializes DB on startup
  - `run_bot()` - Main async event loop for polling
  - `set_bot_commands()` - Registers /start, /help, /daily, /history, /complex commands
  - `on_startup()`, `on_shutdown()` - Lifecycle hooks
- **Dependencies**: aiogram 3.22+, config.BOT_TOKEN
- **Features**: Signal handling (SIGINT, SIGTERM), FSM context management, polling mode

#### Telegram Handlers (`aiogram_handlers.py`)
- **Command Handlers**: /start, /help, /daily, /history, /complex
- **Callback Handlers**: Inline buttons and keyboard responses
- **State Machines**: FSMContext for multi-step conversations
- **Storage**: User registration, message tracking, reading history
- **Integration Points**:
  - `services.storage_service` - User/message persistence
  - `services.reading_service` - Reading CRUD
  - `services.card_service` - Card retrieval
  - `dynamo_tarot_data` - Daily card management

#### FastAPI Application (`fastapi_app.py`)
- **Type**: REST API with administrative interface
- **Authentication**: HTTPBasic (admin panel), APIKeyHeader (programmatic access)
- **Features**:
  - Admin panel at `/` (HTML template-based)
  - Swagger UI at `/docs`
  - ReDoc at `/redoc`
  - Mini-app support at `/mini-app` (Svelte-based)
- **Key Endpoints**:
  - Bot text management (`/api/bot-texts`)
  - Tarot card management (`/api/cards`)
  - User management (`/api/users`)
  - Reading management (`/api/readings`)
  - OpenAI prompt management (`/api/openai-prompts`)
  - Button management (`/api/buttons`)
  - Statistics (`/api/statistics`)
  - Image upload (`/api/upload-image`, `/api/upload-card-image`)

---

## 3. Services Layer

### Service Modules (`services/`)

#### User Service (`user_service.py`)
**Functions**:
- `register_user()` - Register/update user in DB with validation
- `get_user()` - Retrieve user by telegram_id
- `update_user()` - Update user properties (username, first_name, etc.)

**Error Handling**: Custom exceptions (ValidationError, DatabaseError, NotFoundError)

**Database Model**: Uses dynamo_models.UserModel (transitioning to PostgreSQL)

#### Reading Service (`reading_service.py`)
**Functions**:
- `create_reading()` - Create tarot reading with cards and interpretation
- `get_user_readings()` - Retrieve user's reading history
- `get_reading()` - Get specific reading by ID

**Data Structure**: ReadingModel with CardMap list for card positions/orientations

#### Card Service (`card_service.py`)
**Functions**:
- `get_random_card_data()` - Returns random card + orientation
- `get_current_utc_date()` - UTC date tracking for daily limits
- `get_card_by_id()` - Card lookup by ID

**Daily Limit Logic**: Tracks daily card per user using last_daily_reading timestamp

#### OpenAI Service (`openai_service.py`)
**Functions**:
- `enhance_card_meaning()` - AI enhancement of basic card meaning
- `generate_reading_interpretation()` - Multi-card interpretation generation

**Configuration**: Uses OPENAI_API_KEY, model, temperature, max_tokens from config

#### Message Service (`message_service.py`)
**Functions**:
- `save_user_message()` - Store user messages for history
- `save_bot_message()` - Store bot responses

#### Storage Service (`storage_service.py`)
**Purpose**: Abstraction layer over database implementation
**Variants**:
- `storage_service_postgresql.py` - PostgreSQL implementation
- `storage_service_dynamodb.py` - DynamoDB implementation (legacy)

#### Database Service (`database_service.py`)
**Functions**:
- `init_db()` - Initialize database connection
- `create_tables()` - Create schema
- `populate_default_data()` - Load initial data

**Database Selection**: Configuration-driven via `get_db_config()`

---

## 4. Database Models and Schema

### Current Architecture: PostgreSQL with DynamoDB Legacy Support

#### PostgreSQL Models (`models/postgresql_models.py`)

**User**
```python
telegram_id: Integer (PK, unique)
username: String(255)
first_name, last_name, display_name: String(255)
gender: String(50)
language_code: String(10)
is_active: Boolean
is_premium: Boolean
premium_until: DateTime
daily_readings, total_readings: Integer
last_daily_reading: DateTime
created_at, updated_at: DateTime
```

**Card**
```python
card_id: String(50) (PK, unique)
name: String(255)
arcana: String(50) [Major/Minor]
number: Integer
suit: String(50)
element: String(50)
keywords: JSON
description, upright_meaning, reversed_meaning: Text
love_upright, love_reversed, career_upright, etc.: Text
image_url: String(500)
```

**Reading**
```python
reading_id: String(100) (PK, unique)
user_id: Integer (FK → users.id)
layout_type: String(50) [single/three/celtic]
question: Text
interpretation: Text
is_daily: Boolean
created_at: DateTime
```

**ReadingCard**
```python
reading_id: Integer (FK)
card_id: Integer (FK)
position: String [upright/reversed]
is_reversed: Boolean
```

**UserMessage**
```python
message_id: String (PK)
telegram_id: Integer
chat_id: Integer
message_text: Text
message_type: String [text/command/callback]
timestamp: DateTime
```

#### Legacy DynamoDB Models (`models/`)
- `card_model.py` - CardModel with CardMap nested attributes
- `reading_model.py` - ReadingModel with card list
- `user_model.py` - UserModel with metadata
- `button_model.py` - ButtonModel for UI buttons
- `bot_text_model.py` - BotTextModel for messages
- `openai_prompt_model.py` - OpenAIPromptModel for AI templates
- `user_message_model.py` - UserMessageModel for message history

**Migration Status**: All DynamoDB modules marked as "DEPRECATED" - PostgreSQL is the primary database now.

---

## 5. External API Integrations

### Telegram API (`aiogram` 3.22+)
- **Bot Setup**: Token authentication via BOT_TOKEN env var
- **Communication**: Polling mode (HTTP long-polling)
- **Message Types**: Text, callback queries, inline keyboards
- **User Data**: telegram_id, username, first_name, last_name, language_code
- **Features**: Command handling, FSM (Finite State Machine), middleware support

### OpenAI API (v2.1+)
- **Models Supported**: GPT-4 (configurable)
- **Use Cases**:
  - Card meaning enhancement
  - Reading interpretation generation
  - Custom prompts via system prompt templates
- **Configuration**: API key, model, temperature (0.7), max_tokens (500)
- **Error Handling**: Fallback to basic meaning if API fails

### Stripe API (Optional)
- **Purpose**: Payment processing for premium features
- **Router**: `scripts/stripe_payment_api.py` (commented out in fastapi_app.py)
- **Status**: Not yet fully integrated

### AWS S3 (Optional, Deprecated)
- **Purpose**: Image storage (card images)
- **Usage**: Conditional on USE_S3_FOR_IMAGES env var
- **Functions**: `upload_fileobj()`, `list_images()`, `check_s3_connection()`
- **Status**: Legacy AWS integration, being phased out

---

## 6. Configuration and Environment

### Main Configuration File (`config.py`)
**Classes**:
- `GeneralConfig` - DEBUG, ENVIRONMENT, file paths
- `TelegramConfig` - TELEGRAM_TOKEN, webhook settings
- `AWSConfig` - S3 settings (deprecated)
- `OpenAIConfig` - API key, model, parameters
- `DatabaseConfig` - DATABASE_URL, pool settings
- `WebConfig` - HOST, PORT, FASTAPI_PORT

**Database Configuration**:
```python
DATABASE_URL = postgresql://tarobot:password@host:port/tarobot
USE_POSTGRESQL = True  # Always uses PostgreSQL now
SQLALCHEMY_ENGINE_OPTIONS = {
    'pool_size': 10,
    'max_overflow': 20,
    'pool_timeout': 30,
    'pool_recycle': 1800
}
```

### Environment Variables
**Required**:
- `TELEGRAM_TOKEN` - Telegram bot token
- `DATABASE_URL` - PostgreSQL connection string

**Optional**:
- `OPENAI_API_KEY` - OpenAI API key for interpretations
- `USE_S3_FOR_IMAGES` - Enable S3 image storage (default: False)
- `S3_BUCKET_NAME` - S3 bucket name
- `ADMIN_USERNAME`, `ADMIN_PASSWORD` - Admin panel credentials
- `DEBUG` - Debug mode (default: False)
- `ENVIRONMENT` - prod/staging/dev (default: prod)

### .env File Example
```
TELEGRAM_TOKEN=your_token_here
DATABASE_URL=postgresql://tarobot:password@localhost:5432/tarobot
OPENAI_API_KEY=your_openai_key
ADMIN_USERNAME=admin
ADMIN_PASSWORD=your_password
DEBUG=False
USE_POSTGRESQL=True
```

---

## 7. Testing Structure

### Unit Tests (`tests/`)

**Service Tests** (`tests/services/`):
- `test_user_service.py` - User registration, retrieval, updates
- `test_reading_service.py` - Reading CRUD operations
- `test_card_service.py` - Card retrieval, daily card logic
- `test_openai_service.py` - AI enhancement and interpretation
- `test_message_service.py` - Message persistence
- `test_storage_service.py` - Database abstraction layer

**API Tests** (`tests/`):
- `test_api_simplified_fixed.py` - FastAPI endpoint testing
- `test_telegram_api.py` - Telegram integration tests
- `test_dynamodb_*.py` - Legacy DynamoDB tests

**Test Configuration** (`tests/conftest.py`):
- Pytest fixtures for database mocking
- Mock DynamoDB/PostgreSQL sessions
- Test data factories

### BDD Tests (`features/`)

**Framework**: Behave with Gherkin syntax (Russian language)

**Feature Files**:
- `user_registration.feature` - User onboarding flow
- `daily_reading.feature` - Daily card distribution
- `complex_reading.feature` - Multi-card layouts
- `reading_history.feature` - History browsing
- `premium_subscription.feature` - Premium feature tests (Russian texts)
- `admin_panel.feature` - Admin interface testing
- `mini_app.feature` - Telegram Mini App
- `database.feature` - PostgreSQL migration and operations
- `error_handling.feature` - Error scenarios

**Step Definitions** (`features/steps/`):
- `common_steps.py` - Shared step implementations
- `generated_steps.py` - Auto-generated no-op stubs

**Test Database**:
- Separate PostgreSQL database: `tarobot_test`
- Configured via `.env.test`

### Running Tests

```bash
# All tests
pytest

# With coverage
pytest --cov=. --cov-report=html

# BDD tests
behave

# Specific feature
behave features/daily_reading.feature

# BDD with tags
behave --tags=@critical
```

### Test Markers
```python
@pytest.mark.slow          # Slow tests
@pytest.mark.integration   # Integration tests
@pytest.mark.unit         # Unit tests
```

---

## 8. Project Dependencies

### Core Dependencies (`requirements.txt` / `pyproject.toml`)

**Web Framework**:
- fastapi >= 0.118.0
- uvicorn[standard] >= 0.37.0
- gunicorn >= 23.0.0
- jinja2 >= 3.1.6

**Telegram Bot**:
- aiogram >= 3.22.0 (primary)
- python-telegram-bot >= 22.5 (legacy, for backward compatibility)

**Database**:
- sqlalchemy >= 2.0.43
- psycopg2-binary >= 2.9.10
- pynamodb (for legacy DynamoDB)

**Data & API**:
- pydantic >= 2.11.10
- requests >= 2.32.5
- openai >= 2.1.0
- python-multipart >= 0.0.20

**Configuration**:
- python-dotenv >= 1.1.1

**Testing**:
- pytest >= 8.4.2
- pytest-asyncio >= 1.2.0
- behave >= 1.3.3
- anyio >= 4.11.0

**Development** (`dev` group):
- black >= 25.9.0
- flake8 >= 7.3.0
- mypy >= 1.18.2
- isort >= 6.1.0
- pytest-cov >= 7.0.0

**Python Version**: 3.11, 3.12, 3.13 supported

---

## 9. API Endpoints Summary

### Authentication
- Basic Auth: Admin panel (`/`)
- API Key Header: Programmatic access (X-API-Key)

### Bot Text Management
```
GET    /api/bot-texts
GET    /api/bot-text/key/{key}
POST   /api/bot-text              (requires API key)
PUT    /api/bot-text/key/{key}    (requires API key)
DELETE /api/bot-text/key/{key}    (requires API key)
```

### Cards Management
```
GET    /api/cards
GET    /api/card/{card_key}
GET    /api/card/random
POST   /api/card                  (requires API key)
PUT    /api/card/{card_key}       (requires API key)
POST   /api/upload-card-image     (requires API key)
```

### User Management
```
GET    /api/users                 (admin only)
GET    /api/user/{telegram_id}    (requires API key)
```

### Reading Management
```
GET    /api/readings              (admin only)
GET    /api/reading/{reading_id}  (requires API key)
GET    /api/user/{telegram_id}/readings
POST   /api/reading
POST   /api/user/{telegram_id}/daily-card
```

### OpenAI Prompts
```
GET    /api/openai-prompts
GET    /api/openai-prompt/{prompt_id}
POST   /api/openai-prompt         (requires API key)
PUT    /api/openai-prompt/{prompt_id}
DELETE /api/openai-prompt/{prompt_id}
```

### Buttons Management
```
GET    /api/buttons
GET    /api/buttons/category/{category}
GET    /api/button/{button_id}
POST   /api/button                (requires API key)
PUT    /api/button/{button_id}    (requires API key)
DELETE /api/button/{button_id}    (requires API key)
```

### Statistics & Health
```
GET    /api/statistics            (admin only)
GET    /health
```

### File Uploads
```
POST   /api/upload-image          (requires API key)
GET    /api/images                (requires API key)
```

---

## 10. File Structure Overview

```
ValTarobot/
├── main.py                          # Entry point (bot + API)
├── bot.py                           # Telegram bot initialization
├── fastapi_app.py                   # FastAPI app (1258 lines)
├── aiogram_handlers.py              # Telegram command handlers
├── config.py                        # Configuration management
├── exceptions.py                    # Custom exceptions
├── error_handler.py                 # Error handling utilities
├── logging_config.py                # Logging setup
│
├── models/                          # Database models
│   ├── base.py                      # DynamoDB base config
│   ├── postgresql_models.py         # PostgreSQL models
│   ├── card_model.py                # Card model (DynamoDB)
│   ├── reading_model.py             # Reading model (DynamoDB)
│   ├── user_model.py                # User model (DynamoDB)
│   ├── bot_text_model.py            # Bot text model
│   ├── button_model.py              # Button model
│   ├── openai_prompt_model.py       # AI prompt model
│   ├── user_message_model.py        # Message model
│   └── utils.py
│
├── services/                        # Business logic layer
│   ├── database_service.py          # DB initialization
│   ├── user_service.py              # User operations
│   ├── reading_service.py           # Reading operations
│   ├── card_service.py              # Card operations
│   ├── openai_service.py            # AI integration
│   ├── message_service.py           # Message operations
│   ├── storage_service.py           # DB abstraction
│   ├── storage_service_postgresql.py
│   └── storage_service_dynamodb.py
│
├── api_routers/                     # FastAPI route groups
│   ├── auth.py
│   ├── users_router.py
│   ├── tarot_cards_router.py
│   ├── readings_router.py
│   ├── bot_texts_router.py
│   ├── buttons_router.py
│   ├── openai_prompts_router.py
│   ├── images_router.py
│   └── statistics_router.py
│
├── db_postgresql.py                 # PostgreSQL connection manager
├── db.py                            # DynamoDB manager (deprecated)
├── sqlalchemy_models.py             # SQLAlchemy adapters (for tests)
│
├── handlers.py                      # Legacy command handlers
├── dynamo_handlers.py               # DynamoDB-specific handlers
├── dynamo_models.py                 # Legacy DynamoDB models
├── dynamo_tarot_data.py             # Card data management
├── dynamo_bot_texts.py              # Bot text management
├── dynamo_buttons.py                # Button management
│
├── tests/                           # Unit tests
│   ├── services/
│   │   ├── test_user_service.py
│   │   ├── test_reading_service.py
│   │   ├── test_card_service.py
│   │   ├── test_openai_service.py
│   │   ├── test_message_service.py
│   │   └── test_storage_service.py
│   ├── conftest.py
│   ├── test_api_simplified_fixed.py
│   ├── test_telegram_api.py
│   └── [40+ other test files]
│
├── features/                        # BDD tests
│   ├── user_registration.feature
│   ├── daily_reading.feature
│   ├── complex_reading.feature
│   ├── reading_history.feature
│   ├── premium_subscription.feature
│   ├── admin_panel.feature
│   ├── mini_app.feature
│   ├── database.feature
│   ├── error_handling.feature
│   ├── steps/
│   │   ├── common_steps.py
│   │   └── generated_steps.py
│   └── environment.py
│
├── scripts/                         # Utility scripts
│   ├── init_postgresql.py           # PostgreSQL initialization
│   ├── run_bot.py                   # Bot launcher
│   ├── run_server.py                # Server launcher
│   ├── analytics_api.py             # Analytics router
│   └── [50+ other scripts]
│
├── data/                            # Data files
│   ├── Tarot_Cards.json
│   ├── Tarot_BotTexts.json
│   ├── Tarot_Buttons.json
│   ├── Tarot_OpenAIPrompts.json
│   └── [other JSON data]
│
├── docs/                            # Documentation
│   ├── system_architecture.md       # Architecture diagrams (Mermaid)
│   ├── svelte_integration.md
│   └── tasks.md
│
├── codev/                           # Codev methodology
│   ├── protocols/
│   │   └── spider-solo/protocol.md
│   ├── specs/                       # Technical specifications
│   ├── plans/                       # Implementation plans
│   └── reviews/                     # Code reviews
│
├── static/                          # Static files & mini-app
│   └── mini-app/                    # Svelte mini-app (built)
│
├── templates/                       # Jinja2 templates
│   ├── index.html                   # Admin panel
│   └── upload_images.html
│
├── pyproject.toml                   # Project config & dependencies
├── requirements.txt                 # Frozen dependencies
├── README.md                        # Project readme
├── CLAUDE.md                        # Claude usage notes
└── behave.ini                       # Behave configuration
```

---

## 11. Development Workflow

### Codev Methodology

The project follows **SPIDER-SOLO** protocol (single-agent variant):
- **Specifications** (`codev/specs/`) - Technical requirements
- **Plans** (`codev/plans/`) - Implementation roadmaps
- **Ides Loop** (Implementation → Defense → Evaluation)
- **Reviews** (`codev/reviews/`) - Post-implementation analysis

### File Naming Convention
- Specs/Plans/Reviews use: `####-descriptive-name.md` format
- Example: `0001-telegram-bot-rust-migration.md`

### Key Development Principles
1. **DRY** - Avoid code duplication
2. **Modularity** - Loose coupling, clear interfaces
3. **Contract Programming** - Pre/post conditions, tests

---

## 12. Data Flow Diagrams

### User Registration Flow
```
User sends /start
    ↓
aiogram_handlers receives message
    ↓
register_user() in user_service
    ↓
UserModel.create() or update
    ↓
PostgreSQL INSERT/UPDATE
    ↓
Bot sends welcome message
```

### Daily Reading Request
```
User sends /daily
    ↓
check can_read_daily (last_daily_reading < 24h ago)
    ↓
get_daily_card(telegram_id)
    ↓
CardModel.scan() → random selection
    ↓
Save to readings table
    ↓
Generate interpretation (OpenAI if available)
    ↓
Bot sends card image + interpretation
```

### Complex Reading with AI
```
User sends /complex
    ↓
FSMContext for multi-step input
    ↓
get_random_card() × N (Celtic cross = 10 cards)
    ↓
create_reading() with cards list
    ↓
generate_reading_interpretation() via OpenAI
    ↓
Save interpretation to DB
    ↓
Format response with keyboard buttons
    ↓
Bot sends interpretation
```

---

## 13. Database Connection Flow

### PostgreSQL Setup
1. **Initialization**: `DatabaseManager.init_db()` creates connection pool
2. **Engine Creation**: SQLAlchemy with QueuePool (pool_size=10, max_overflow=20)
3. **Session Management**: Context managers for automatic commit/rollback
4. **Table Creation**: `Base.metadata.create_all()`

### Connection Pooling
```python
SQLALCHEMY_ENGINE_OPTIONS = {
    'pool_size': 10,           # Initial connections
    'max_overflow': 20,        # Additional connections allowed
    'pool_timeout': 30,        # Seconds to wait for available connection
    'pool_recycle': 1800,      # Recycle connections after 30 minutes
}
```

---

## 14. Key Architecture Decisions

### Why PostgreSQL over DynamoDB?
- **Relational Data**: User-Reading relationships benefit from SQL
- **Transactions**: Better support for ACID properties
- **Cost**: Predictable pricing vs. serverless billing
- **Complex Queries**: Easier filtering/joining with SQL
- **Standardization**: Wider adoption and tooling

### Why aiogram over python-telegram-bot?
- **Async Native**: Better async/await support
- **FSM**: Built-in Finite State Machine for conversations
- **Performance**: Lighter and faster
- **Modern API**: Follows Telegram Bot API v6.0+

### Why FastAPI?
- **Performance**: Among fastest Python frameworks (Uvicorn + Starlette)
- **Type Safety**: Built-in Pydantic validation
- **Auto Documentation**: Swagger UI + ReDoc
- **Async Support**: Native async/await
- **Modern Python**: 3.7+ async features

---

## 15. Known Limitations and Technical Debt

### Limitations
1. **Telegram Webhook**: Polling mode only (not webhook-based)
2. **Scalability**: Single-threaded bot polling, no load balancing
3. **Rate Limits**: No rate limiting on API endpoints
4. **File Uploads**: S3 integration optional and not primary
5. **Payment Processing**: Stripe API partially implemented

### Technical Debt
1. **DynamoDB Legacy**: Multiple deprecated DynamoDB model files
2. **Mixed Storage Layers**: Storage_service abstraction with multiple implementations
3. **Test Coverage**: Many legacy test files for deprecated features
4. **Import Paths**: Some circular import protection needed
5. **Documentation**: Architecture doc uses outdated DynamoDB diagrams

---

## 16. Performance Considerations

### Database
- Connection pooling with 10 initial connections
- Connection recycling every 30 minutes
- Query optimization via SQLAlchemy ORM

### Bot
- Memory-based FSM storage (MemoryStorage)
- Polling interval adjustable via aiogram config
- No message queue (direct synchronous processing)

### API
- Uvicorn with 4 workers on production (via Gunicorn)
- CORS enabled for all origins (may need restriction)
- Template caching via Jinja2

---

## 17. Security Considerations

### Current Implementation
- Basic HTTP authentication for admin panel
- API key header for programmatic access
- Environment variable for sensitive data (tokens, keys)
- SQLAlchemy parameterized queries (SQL injection protection)

### Recommendations for Production
- HTTPS/TLS for all API endpoints
- Rate limiting on public endpoints
- Input validation for all user inputs
- CORS restriction to specific domains
- JWT tokens instead of HTTP Basic Auth
- Database secrets in external vault (HashiCorp Vault, AWS Secrets Manager)

---

## Conclusion

ValTarobot is a well-structured Python application with clear separation of concerns. The migration from DynamoDB to PostgreSQL is largely complete but contains legacy code. The project demonstrates modern Python practices with FastAPI, aiogram, SQLAlchemy, and comprehensive testing (both unit and BDD).

**Key Strengths**:
- Clean service-based architecture
- Comprehensive test coverage (unit + BDD)
- Configuration-driven flexibility
- Clear API documentation (Swagger)
- Structured development methodology (Codev)

**Areas for Improvement**:
- Remove legacy DynamoDB code
- Consolidate storage service implementations
- Add rate limiting and better security
- Implement webhook-based Telegram communication
- Improve scalability with message queues (Celery/RQ)

