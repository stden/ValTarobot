# ValTarobot Quick Reference

## Quick Facts
- **Project**: Telegram Tarot Bot with FastAPI REST API
- **Language**: Python 3.11+
- **Main DB**: PostgreSQL (DynamoDB deprecated)
- **Bot Framework**: aiogram 3.22+
- **API Framework**: FastAPI 0.118+
- **Async**: Yes (async/await throughout)
- **Architecture**: Service-oriented with clean separation

## Key Files & Line Counts
```
fastapi_app.py          1258    # Main API server
bot.py                   181    # Telegram bot init
main.py                   49    # Entry point
config.py               172    # Configuration
aiogram_handlers.py     399    # Command handlers
handlers.py             399    # Legacy handlers
```

## Critical Entry Points
1. **Bot**: `bot.py:run_bot()` - Main event loop
2. **API**: `fastapi_app.py` - REST endpoints on port 8000/8080
3. **Launcher**: `main.py` - Starts both bot and API in parallel

## Essential Environment Variables
```bash
TELEGRAM_TOKEN=your_bot_token
DATABASE_URL=postgresql://user:pass@host:5432/tarobot
OPENAI_API_KEY=sk-...
ADMIN_USERNAME=admin
ADMIN_PASSWORD=secure_password
```

## Core Services (services/)
- `user_service.py` - User CRUD & registration
- `reading_service.py` - Tarot reading management
- `card_service.py` - Card retrieval & daily limits
- `openai_service.py` - AI interpretation
- `storage_service.py` - DB abstraction
- `database_service.py` - DB initialization
- `message_service.py` - Message history
- `utils.py` - Common utilities

## Database Models (PostgreSQL)
- `User` - telegram_id (PK), profile data, premium status
- `Card` - card_id (PK), tarot card data with meanings
- `Reading` - reading_id (PK), user_id (FK), layout + interpretation
- `ReadingCard` - junction table (card position & orientation)
- `UserMessage` - message history tracking

## Key API Endpoints
```
Auth:
  POST /admin          # Admin login (Basic Auth)

Users:
  GET  /api/users              # Admin only
  GET  /api/user/{telegram_id}

Cards:
  GET  /api/cards
  GET  /api/card/{card_key}
  GET  /api/card/random
  POST /api/card               # API key required
  PUT  /api/card/{card_key}

Readings:
  GET  /api/readings
  GET  /api/reading/{reading_id}
  GET  /api/user/{telegram_id}/readings
  POST /api/reading

Bot Texts:
  GET  /api/bot-texts
  POST /api/bot-text           # API key required
  PUT  /api/bot-text/key/{key}

OpenAI Prompts:
  GET  /api/openai-prompts
  POST /api/openai-prompt      # API key required

Stats:
  GET  /api/statistics         # Admin only
  GET  /health
```

## Telegram Commands
- `/start` - Register user
- `/help` - Show help
- `/daily` - Get daily card (1x per day limit)
- `/history` - Show reading history
- `/complex` - Multi-card reading with AI

## Testing
```bash
# Unit tests
pytest                              # All tests
pytest tests/services/              # Service tests only
pytest --cov=. --cov-report=html   # With coverage

# BDD tests
behave                                          # All features
behave features/daily_reading.feature          # Specific feature
behave --tags=@critical                        # Tagged tests
```

## Database Connection Pool
```python
pool_size=10              # Initial connections
max_overflow=20           # Additional allowed
pool_timeout=30           # Wait timeout (seconds)
pool_recycle=1800         # Recycle after 30 minutes
```

## Common Configuration Classes (config.py)
- `GeneralConfig` - DEBUG, ENVIRONMENT, file paths
- `TelegramConfig` - TELEGRAM_TOKEN, webhook settings
- `OpenAIConfig` - API key, model, parameters
- `DatabaseConfig` - CONNECTION_URL, pool settings
- `WebConfig` - HOST, PORT, FASTAPI_PORT

## Project Structure Overview
```
ValTarobot/
├── bot.py                    # Telegram bot
├── fastapi_app.py            # REST API
├── main.py                   # Entry point
├── config.py                 # Configuration
├── services/                 # Business logic
├── models/                   # Database models (PostgreSQL)
├── tests/                    # Unit tests (pytest)
├── features/                 # BDD tests (behave)
├── scripts/                  # Utility scripts
├── api_routers/              # FastAPI route groups
├── data/                     # JSON data files
├── docs/                     # Documentation
└── codev/                    # Development methodology
```

## Known Technical Debt
1. Legacy DynamoDB code throughout (models/, db.py)
2. Multiple storage implementations need consolidation
3. Polling mode only (no webhook support)
4. No rate limiting on public endpoints
5. Stripe integration partially implemented

## Recommended Pre-Rust Steps
1. Remove all legacy DynamoDB code
2. Consolidate storage service implementations
3. Add comprehensive integration tests
4. Implement rate limiting
5. Add webhook support

## Performance Characteristics
- Polling interval: Configurable via aiogram
- DB connections: 10 initial + 20 overflow
- Response timeout: 30 seconds
- FSM Storage: In-memory (MemoryStorage)
- API Workers: 4 (production with gunicorn)

## Security Notes
- Admin panel: Basic HTTP auth (not production-ready)
- API: API key via X-API-Key header
- Secrets: Environment variables (.env file)
- SQL: Parameterized queries (SQLAlchemy protection)
- CORS: Currently open to all origins

## Useful Commands
```bash
# Start bot + API
python main.py

# Start only bot
python -m bot

# Start only API
uvicorn fastapi_app:app --host 0.0.0.0 --port 8000

# Run tests
pytest
behave

# Format code
black .
isort .

# Lint
flake8 .
mypy .

# Build Docker
docker build -t valtarobot .
```

## Documentation Resources
- `/docs` - Swagger API documentation
- `/redoc` - ReDoc API documentation
- `docs/system_architecture.md` - Architecture diagrams (Mermaid)
- `CLAUDE.md` - Development methodology notes
- `README.md` - Project overview

## Version Info
- Python: 3.11, 3.12, 3.13
- FastAPI: 0.118.0+
- aiogram: 3.22.0+
- SQLAlchemy: 2.0.43+
- psycopg2: 2.9.10+

## Contact Points for Code Changes
- Bot logic: `aiogram_handlers.py`, `services/`
- API logic: `fastapi_app.py`, `api_routers/`
- DB operations: `services/storage_service.py`, `models/`
- Configuration: `config.py`
- Tests: `tests/services/`, `features/`

---

For detailed analysis, see: `CODEBASE_ANALYSIS.md`
