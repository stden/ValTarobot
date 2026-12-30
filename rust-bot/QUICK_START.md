# ValTarobot Rust - Quick Start Guide

**Last Updated**: 2025-11-05

---

## 🚀 Quick Commands

### Build & Run

```bash
cd /srv/ValTarobot/rust-bot

# Development build
cargo build

# Release build (optimized)
cargo build --release

# Run the bot
cargo run

# Run with logs
RUST_LOG=debug cargo run
```

### Testing

```bash
# Run all tests
cargo test

# Run integration tests only
cargo test --test integration_test

# Run specific test
cargo test test_full_onboarding_flow

# Run tests with output
cargo test -- --nocapture

# Run tests with database
DATABASE_URL=postgresql://user:pass@host/db cargo test
```

### Code Quality

```bash
# Check for errors (fast)
cargo check

# Run linter
cargo clippy

# Auto-fix issues
cargo clippy --fix

# Format code
cargo fmt

# Check formatting
cargo fmt -- --check
```

### Maintenance

```bash
# Update dependencies
cargo update

# Security audit
cargo audit

# Check outdated packages
cargo outdated

# Clean build artifacts
cargo clean
```

---

## 📁 Project Structure

```
rust-bot/
├── src/
│   ├── main.rs              # Entry point, bot dispatcher
│   ├── config.rs            # Environment configuration
│   ├── error.rs             # Error types
│   ├── bot/
│   │   ├── handlers/        # Command handlers
│   │   │   ├── start.rs     # /start + onboarding
│   │   │   ├── daily.rs     # Daily card
│   │   │   ├── layouts.rs   # Custom spreads
│   │   │   └── additional.rs# /help, /history
│   │   ├── states.rs        # FSM states
│   │   └── keyboards.rs     # Inline keyboards
│   ├── services/
│   │   ├── user.rs          # User management
│   │   ├── card.rs          # Card selection
│   │   ├── reading.rs       # Reading CRUD
│   │   ├── storage.rs       # Bot texts/buttons
│   │   ├── openai.rs        # AI integration
│   │   └── message.rs       # Message logging
│   └── database/
│       ├── pool.rs          # Connection pooling
│       └── models.rs        # Data structures
├── tests/
│   └── integration_test.rs  # Integration tests
├── Cargo.toml               # Dependencies
└── .env                     # Configuration (not in git)
```

---

## ⚙️ Configuration

### Required Environment Variables

Create a `.env` file in `rust-bot/` directory:

```env
# Telegram Bot Token
TELEGRAM_BOT_TOKEN=your_bot_token_here

# Database Connection
DATABASE_URL=postgresql://tarobot:password@138.201.250.178:5432/tarobot
DB_MAX_CONNECTIONS=20

# OpenAI API
OPENAI_API_KEY=your_openai_api_key_here
OPENAI_MODEL=gpt-4o-mini

# Mini App URL
MINI_APP_URL=https://your-domain.com/mini-app

# Logging
RUST_LOG=info,valtarobot=debug
```

### Copy from Example

```bash
cp .env.example .env
# Then edit .env with your actual values
```

---

## 🔍 Debugging

### Enable Debug Logging

```bash
# All debug logs
RUST_LOG=debug cargo run

# Only valtarobot debug, rest info
RUST_LOG=info,valtarobot=debug cargo run

# Specific module debug
RUST_LOG=info,valtarobot::services::openai=debug cargo run
```

### Common Issues

**Issue**: `error: current package believes it's in a workspace`
```bash
# Solution: Already fixed with [workspace] in Cargo.toml
cargo clean
cargo build
```

**Issue**: Database connection failed
```bash
# Check DATABASE_URL in .env
# Verify PostgreSQL is running
psql $DATABASE_URL -c "SELECT 1"
```

**Issue**: OpenAI API errors
```bash
# Check OPENAI_API_KEY is set
# Bot will fallback to basic card meanings
```

---

## 🧪 Testing Guide

### Run Tests with Database

```bash
# Set test database URL
export DATABASE_URL="postgresql://tarobot:password@host/tarobot_test"

# Run tests
cargo test --test integration_test

# Run with verbose output
cargo test --test integration_test -- --show-output
```

### Test Individual Features

```bash
# Test onboarding
cargo test test_full_onboarding_flow -- --nocapture

# Test daily card
cargo test test_daily_card_cooldown -- --nocapture

# Test readings
cargo test test_single_card_reading -- --nocapture
```

---

## 📊 Performance Monitoring

### Memory Usage

```bash
# While bot is running
ps aux | grep valtarobot

# Or use htop
htop -p $(pgrep valtarobot)
```

### CPU Profiling

```bash
# Install flamegraph
cargo install flamegraph

# Profile the bot
cargo flamegraph

# Open flamegraph.svg in browser
```

### Database Connections

```bash
# Check active connections
psql $DATABASE_URL -c "SELECT count(*) FROM pg_stat_activity WHERE datname='tarobot'"
```

---

## 🚢 Deployment

### Build Release Binary

```bash
# Optimized release build
cargo build --release

# Binary location
ls -lh target/release/valtarobot

# Test release binary
./target/release/valtarobot
```

### Install as Service

```bash
# Copy binary
sudo cp target/release/valtarobot /usr/local/bin/

# Copy .env to service directory
sudo mkdir -p /srv/valtarobot-rust
sudo cp .env /srv/valtarobot-rust/

# Copy systemd service file
sudo cp valtarobot-rust.service /etc/systemd/system/

# Enable and start
sudo systemctl daemon-reload
sudo systemctl enable valtarobot-rust
sudo systemctl start valtarobot-rust

# Check status
sudo systemctl status valtarobot-rust

# View logs
sudo journalctl -u valtarobot-rust -f
```

---

## 🔄 Development Workflow

### Making Changes

```bash
# 1. Create feature branch (if using git)
git checkout -b feature/my-feature

# 2. Make changes to code

# 3. Format and check
cargo fmt
cargo clippy

# 4. Run tests
cargo test

# 5. Build and verify
cargo build
cargo run

# 6. Commit changes
git add .
git commit -m "Add my feature"
```

### Adding New Command

1. Create handler in `src/bot/handlers/`
2. Add to `Command` enum in `main.rs`
3. Add to dispatcher in `main.rs`
4. Write tests in `tests/integration_test.rs`
5. Update documentation

---

## 📚 Key Files Reference

### Configuration
- `Cargo.toml` - Dependencies and build config
- `.env` - Runtime configuration
- `src/config.rs` - Config struct and parsing

### Bot Core
- `src/main.rs` - Bot initialization and dispatcher
- `src/bot/states.rs` - FSM state definitions
- `src/error.rs` - Error types

### Handlers
- `src/bot/handlers/start.rs` - Registration, onboarding
- `src/bot/handlers/daily.rs` - Daily card feature
- `src/bot/handlers/layouts.rs` - Custom spreads
- `src/bot/handlers/additional.rs` - Help, history, navigation

### Services (Business Logic)
- `src/services/user.rs` - User CRUD operations
- `src/services/card.rs` - Card selection, daily cooldown
- `src/services/reading.rs` - Reading CRUD operations
- `src/services/storage.rs` - Bot texts, button texts
- `src/services/openai.rs` - OpenAI API integration
- `src/services/message.rs` - Message logging

### Database
- `src/database/models.rs` - Data structures
- `src/database/pool.rs` - Connection pool setup

---

## 🎯 Common Tasks

### Update Bot Text

Bot texts are stored in PostgreSQL:

```sql
-- Connect to database
psql $DATABASE_URL

-- View all texts
SELECT key, LEFT(text, 50) FROM bot_texts;

-- Update a text
UPDATE bot_texts SET text = 'New text' WHERE key = 'start_greeting';
```

Bot will use new text immediately (no restart needed).

### Add New Card Spread

1. Add handler in `src/bot/handlers/layouts.rs`
2. Add button in database:
   ```sql
   INSERT INTO buttons (button_id, text, category, is_visible)
   VALUES ('my_layout_button', 'My Layout', 'layout', true);
   ```
3. Add to keyboard in `src/bot/keyboards.rs`
4. Test with `cargo run`

### Monitor Errors

```bash
# Watch for errors in logs
sudo journalctl -u valtarobot-rust -f | grep ERROR

# Or if running locally
RUST_LOG=error cargo run 2>&1 | grep ERROR
```

---

## 🆘 Troubleshooting

### Bot Not Responding

```bash
# Check if running
systemctl status valtarobot-rust

# Check logs
journalctl -u valtarobot-rust -n 50

# Restart
systemctl restart valtarobot-rust
```

### Database Errors

```bash
# Test connection
psql $DATABASE_URL -c "SELECT 1"

# Check pool settings in .env
# DB_MAX_CONNECTIONS should be <= PostgreSQL max_connections
```

### OpenAI Timeouts

Bot will automatically fallback to basic card meanings if OpenAI is slow or fails.

```bash
# Check OpenAI status
curl https://status.openai.com/api/v2/status.json
```

---

## 📖 Additional Resources

### Documentation
- [Teloxide Book](https://docs.rs/teloxide/)
- [SQLx Guide](https://docs.rs/sqlx/)
- [Tokio Tutorial](https://tokio.rs/tokio/tutorial)

### Project Docs
- [MIGRATION_COMPLETE.md](MIGRATION_COMPLETE.md) - Full migration report
- [PHASE6_TESTING.md](PHASE6_TESTING.md) - Testing guide
- [README.md](README.md) - Project overview

### Get Help
```bash
# Telegram Bot API
# https://core.telegram.org/bots/api

# Rust documentation
cargo doc --open
```

---

## ✅ Quick Health Check

Run this to verify everything is working:

```bash
#!/bin/bash
echo "=== ValTarobot Rust Health Check ==="

# 1. Check build
echo "1. Checking build..."
cargo check && echo "✅ Build OK" || echo "❌ Build failed"

# 2. Check database
echo "2. Checking database..."
psql $DATABASE_URL -c "SELECT 1" > /dev/null 2>&1 && echo "✅ DB OK" || echo "❌ DB failed"

# 3. Check .env
echo "3. Checking .env..."
[ -f .env ] && echo "✅ .env exists" || echo "❌ .env missing"

# 4. Check tests
echo "4. Checking tests..."
cargo test --quiet && echo "✅ Tests OK" || echo "❌ Tests failed"

echo "=== Health Check Complete ==="
```

---

*For detailed information, see [MIGRATION_COMPLETE.md](MIGRATION_COMPLETE.md)*
