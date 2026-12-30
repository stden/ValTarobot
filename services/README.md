# Service Layer Documentation

This document provides an overview of the service layer in the ValTarobot application. The service layer is responsible for encapsulating business logic and providing a clean interface for the presentation layer to interact with the data layer.

## Service Layer Architecture

The service layer follows these principles:
- **Separation of Concerns**: Each service is responsible for a specific domain of functionality
- **Abstraction**: Services hide the implementation details of data access and business logic
- **Consistency**: Services provide consistent error handling and logging
- **Testability**: Services are designed to be easily testable with mock dependencies

## Available Services

### Database Service
**File**: `database_service.py`

Responsible for database initialization and management.

**Key Functions**:
- `initialize_database()`: Initialize the database, create tables, and populate default data
- `init_db()`: Initialize the database connection
- `create_tables()`: Create tables in the database
- `populate_default_data()`: Populate the database with default data

### Storage Service
**File**: `storage_service.py`

Handles storage operations for bot texts and other static data.

**Key Functions**:
- `get_text(key, **kwargs)`: Get a text by key and format it with the provided kwargs
- `get_all_texts()`: Get all texts from the database
- `update_text(key, text)`: Update a text in the database
- `create_text(key, text, description)`: Create a new text in the database

### User Service
**File**: `user_service.py`

Manages user-related operations.

**Key Functions**:
- `register_user(telegram_id, username, first_name, last_name, display_name, gender)`: Register a user in the database
- `get_user(telegram_id)`: Get a user from the database
- `update_user(telegram_id, **kwargs)`: Update a user in the database
- `complete_onboarding(telegram_id, display_name, gender)`: Complete the onboarding process for a user
- `is_onboarding_completed(telegram_id)`: Check if a user has completed the onboarding process

### Message Service
**File**: `message_service.py`

Handles message-related operations.

**Key Functions**:
- `save_user_message(telegram_id, chat_id, message_text, message_type, additional_data)`: Save a user message to the database
- `save_bot_message(telegram_id, chat_id, message_text, message_type, additional_data)`: Save a bot message to the database
- `get_user_messages(telegram_id, limit)`: Get messages for a user
- `get_chat_history(telegram_id, limit)`: Get the chat history for a user

### Card Service
**File**: `card_service.py`

Manages Tarot card operations.

**Key Functions**:
- `get_random_card()`: Get a random card from the database
- `get_card_by_id(card_id)`: Get a specific card by its ID
- `check_daily_card_availability(telegram_id)`: Check if a user can receive their daily card
- `get_daily_card(telegram_id)`: Get a daily card for a user

### Reading Service
**File**: `reading_service.py`

Handles Tarot reading operations.

**Key Functions**:
- `create_reading(telegram_id, layout_type, cards, question, interpretation)`: Create a new reading in the database
- `get_user_readings(telegram_id, limit)`: Get readings for a user
- `get_reading(reading_id)`: Get a specific reading by ID

### OpenAI Service
**File**: `openai_service.py`

Handles interactions with the OpenAI API.

**Key Functions**:
- `enhance_card_meaning(card_name, is_reversed, basic_meaning)`: Enhance a card meaning using OpenAI
- `generate_reading_interpretation(cards, layout_type, question)`: Generate an interpretation for a reading using OpenAI

## Using the Service Layer

When implementing new features or modifying existing ones, follow these guidelines:

1. **Use services instead of direct database access**: Always use the appropriate service for database operations
2. **Handle errors consistently**: All services include error handling and logging
3. **Add new functionality to the appropriate service**: If you need to add new functionality, add it to the appropriate service or create a new service if necessary
4. **Document new services and functions**: Update this documentation when adding new services or functions

## Error Handling

All services follow a consistent error handling pattern:

1. Wrap database operations in try/except blocks
2. Log errors with appropriate context
3. Return meaningful error messages or default values in case of errors
4. Use boolean return values to indicate success or failure where appropriate