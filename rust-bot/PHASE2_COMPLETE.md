# Phase 2 Complete: /start Command & Onboarding Flow

## ✅ Implementation Summary

Phase 2 successfully implements the complete `/start` command with full onboarding FSM (Finite State Machine) flow.

## 📁 Files Implemented

### Services Layer (`src/services/`)

1. **`user.rs`** (111 lines)
   - `register_user()` - Register new user or update existing (with ON CONFLICT)
   - `get_user()` - Retrieve user by telegram_id
   - `complete_onboarding()` - Save display name, gender, mark onboarding complete
   - Unit tests with `#[sqlx::test]`

2. **`storage.rs`** (100 lines)
   - `get_text()` - Fetch bot texts from PostgreSQL by key
   - `get_text_with_vars()` - Variable substitution `{var_name}` format
   - `get_button_text()` - Fetch button text if visible
   - Unit tests with `#[sqlx::test]`

### Bot Layer (`src/bot/`)

3. **`keyboards.rs`** (91 lines)
   - `main_menu_keyboard()` - Daily card + Mini-app buttons
   - `gender_keyboard()` - Male/Female selection for onboarding
   - `layout_keyboard()` - Spread selection (1/3/10 cards) - Phase 3
   - Unit tests with `#[sqlx::test]`

4. **`handlers/start.rs`** (~145 lines)
   - `start_command()` - Entry point, checks onboarding status
   - `receive_name()` - FSM state: collect user's display name
   - `receive_gender_callback()` - FSM state: handle gender selection
   - Complete dialogue flow with `MyDialogue` type

### Main Application

5. **`main.rs`** (Updated to ~120 lines)
   - Bot initialization with teloxide 0.13
   - InMemStorage for dialogue state management
   - Separate message and callback query handlers
   - Command enum: Start, Help, Daily, History
   - FSM branches for onboarding states
   - Dependency injection: Arc<PgPool>, mini_app_url

## 🔄 FSM Flow Diagram

```
User sends /start
       ↓
   register_user()
       ↓
Check onboarding_completed?
       ↓
  NO → Send "Как тебя зовут?"
       ↓
   BotState::Onboarding(AskingName)
       ↓
   receive_name()
       ↓
   Show gender keyboard
       ↓
   BotState::Onboarding(AskingGender { name })
       ↓
   receive_gender_callback()
       ↓
   complete_onboarding()
       ↓
   Show main menu with mini-app
       ↓
   BotState::ChoosingLayout

YES → Show main menu directly
```

## 🛠️ Technical Achievements

### Architecture Patterns
- **Dependency Injection**: `Arc<PgPool>` shared across handlers
- **Type-safe FSM**: `BotState` and `OnboardingState` enums
- **Dialogue Management**: `InMemStorage<BotState>` with teloxide
- **Error Handling**: Custom `BotResult<T>` with `BotError` enum
- **Testing**: `#[sqlx::test]` integration tests for all services

### Database Integration
- **Compile-time verification**: sqlx macros check SQL at build time
- **Upsert pattern**: `ON CONFLICT` for user registration
- **Dynamic content**: Bot texts from database with variable substitution
- **Visibility flags**: Buttons controlled via `is_visible` flag

### Telegram Features
- **Inline Keyboards**: Reply markup with callback data
- **Mini-app Integration**: `WebAppInfo` button
- **Message Editing**: Update inline keyboard after selection
- **Callback Query Handling**: Answer callbacks, extract data

## 🧪 Compilation Status

```bash
✅ cargo check - SUCCESS
   Finished `dev` profile [unoptimized + debuginfo] target(s) in 0.72s
```

**Warnings** (expected for Phase 2):
- Unused code: `openai_api_key`, `TarotCard`, `Reading` (Phase 3+)
- Unused imports: `pool::create_pool`, `models::*` (will be used)
- `layout_keyboard` not yet used (Phase 4)

## 🔧 Challenges Solved

### 1. dptree Macro Limitations
**Issue**: `dptree::case!` doesn't support nested enum patterns:
```rust
// ❌ Doesn't work
dptree::case![BotState::Onboarding(OnboardingState::AskingName)]
```

**Solution**: Use `dptree::filter` with `matches!` macro:
```rust
// ✅ Works
dptree::filter(|state: BotState|
    matches!(state, BotState::Onboarding(OnboardingState::AskingName))
)
```

### 2. Separate Message/Callback Handlers
**Issue**: Can't branch callback queries directly from message handler

**Solution**: Create separate handler trees and merge with `dptree::entry()`:
```rust
let message_handler = Update::filter_message()...;
let callback_handler = Update::filter_callback_query()...;
let handler = dptree::entry()
    .branch(message_handler)
    .branch(callback_handler);
```

### 3. MaybeInaccessibleMessage API
**Issue**: `message.chat()` returns `&Chat`, not `Option<&Chat>`

**Solution**: Direct access without Option unwrapping:
```rust
let chat = message.chat();
bot.edit_message_text(chat.id, message.id(), text)
```

## 📊 Metrics

- **Lines of Code**: ~467 lines (excluding tests)
- **Test Coverage**: 9 unit tests across 3 service modules
- **Functions**: 11 public functions
- **Database Models**: 4 structs (User, BotText, Button, TarotCard)
- **FSM States**: 2 enums with 7 total variants
- **Compilation Time**: <1 second (incremental)

## 🚀 Next Steps: Phase 3 - Daily Card

Phase 3 will implement:
1. `/daily` command handler
2. OpenAI GPT-4 integration for card interpretation
3. Daily card selection (one random card per day per user)
4. Card interpretation caching
5. Reading history storage

**Estimated Duration**: 2-3 days

## 📝 Testing Checklist

Before production deployment, verify:
- [ ] End-to-end onboarding flow with real Telegram bot
- [ ] Database connection with production PostgreSQL
- [ ] Bot text variables substitution with Cyrillic characters
- [ ] Mini-app URL opens correctly in Telegram
- [ ] Gender selection updates database
- [ ] Main menu displays after onboarding completion
- [ ] Existing users skip onboarding on `/start`

## 🔗 Dependencies

```toml
teloxide = "0.13" (features: macros, ctrlc_handler)
tokio = "1.40" (features: full)
sqlx = "0.8" (features: runtime-tokio, postgres, chrono, uuid)
url = "2.5"
```

---

**Phase 2 Status**: ✅ **COMPLETE**
**Date**: 2025-10-19
**Compilation**: ✅ Success (8 warnings, 0 errors)
