# Service Layer Architecture Guide

## Overview

This guide explains the service layer architecture implemented in the Tarot Bot project. The service layer separates business logic from handlers, making the code more modular, testable, and maintainable.

## Table of Contents

1. [Introduction](#introduction)
2. [Service Layer Structure](#service-layer-structure)
3. [Using Services in Handlers](#using-services-in-handlers)
4. [Testing Services](#testing-services)
5. [Adding New Services](#adding-new-services)
6. [Best Practices](#best-practices)

## Introduction

The service layer architecture is a design pattern that separates business logic from presentation logic. In the context of the Tarot Bot, this means separating the logic that handles Telegram events (handlers) from the logic that performs operations like getting cards, interacting with OpenAI, or saving data to the database.

Benefits of this approach include:
- **Modularity**: Each service has a single responsibility
- **Testability**: Services can be tested in isolation
- **Reusability**: Services can be used by multiple handlers
- **Maintainability**: Changes to business logic don't require changes to handlers

## Service Layer Structure

The service layer is organized into the following services:

### Card Service (`services/card_service.py`)

Handles operations related to Tarot cards:
- Getting a random card
- Getting a card by ID
- Getting a daily card for a user
- Checking if a user can get a daily card

### OpenAI Service (`services/openai_service.py`)

Handles interactions with OpenAI:
- Enhancing card meanings
- Generating interpretations for readings

### Storage Service (`services/storage_service.py`)

Handles database operations:
- Initializing the database
- Getting and updating texts
- Creating and retrieving readings

### User Service (`services/user_service.py`)

Handles user management:
- Registering users
- Getting user information
- Updating user properties
- Managing the onboarding process

### Message Service (`services/message_service.py`)

Handles message operations:
- Saving user messages
- Saving bot messages
- Retrieving message history

## Using Services in Handlers

Here's an example of how to use services in a handler:

```python
async def daily_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle the /daily command."""
    user = update.effective_user
    
    # Save the user's message
    from services.message_service import save_user_message
    save_user_message(
        telegram_id=user.id,
        chat_id=update.effective_chat.id,
        message_text=update.message.text,
        message_type="command"
    )
    
    # Check if the user can get a daily card
    from services.card_service import check_daily_card_availability
    can_get_card, time_until = check_daily_card_availability(user.id)
    
    if not can_get_card:
        # If the user can't get a card, show a message
        from services.storage_service import get_text
        await update.message.reply_text(
            get_text("daily_unavailable", time_until=time_until),
            parse_mode="Markdown"
        )
        return
    
    # Get the daily card
    from services.card_service import get_daily_card
    daily_result = get_daily_card(user.id)
    
    # ... rest of the handler
```

## Testing Services

### Unit Testing

Unit tests for services should test each function in isolation, mocking any dependencies. Here's an example:

```python
def test_get_daily_card(mock_user_model):
    """Test the get_daily_card function."""
    # Mock the UserModel.get method
    with patch('services.card_service.UserModel.get') as mock_get_user:
        # Set up the mock to return a sample user
        mock_get_user.return_value = mock_user_model
        
        # Mock the get_random_card function
        with patch('services.card_service.get_random_card') as mock_get_random_card:
            # Set up the mock to return a sample card
            mock_get_random_card.return_value = (SAMPLE_CARD, True)
            
            # Call the function
            result = get_daily_card(123456789)
            
            # Check that the mocks were called
            mock_get_user.assert_called_once_with(123456789)
            mock_get_random_card.assert_called_once()
            
            # Check the returned result
            assert result['card'] == SAMPLE_CARD
            assert result['is_reversed'] is True
```

### Integration Testing

Integration tests should test the interaction between handlers and services. Here's an example:

```python
@pytest.mark.asyncio
async def test_daily_command_success(mock_update, mock_context):
    """Test the daily_command handler when a card is available."""
    # Mock the message_service.save_user_message function
    with patch('services.message_service.save_user_message') as mock_save_message:
        # Mock the card_service.check_daily_card_availability function
        with patch('services.card_service.check_daily_card_availability') as mock_check:
            # Set up the mock to return that a card is available
            mock_check.return_value = (True, None)
            
            # ... more mocks
            
            # Call the handler
            await daily_command(mock_update, mock_context)
            
            # Check that the mocks were called with the correct arguments
            mock_save_message.assert_called_once_with(
                telegram_id=123456789,
                chat_id=987654321,
                message_text="/daily",
                message_type="command"
            )
            
            # ... more assertions
```

## Adding New Services

To add a new service:

1. Create a new file in the `services/` directory (e.g., `services/new_service.py`)
2. Define functions that perform specific operations
3. Add error handling to each function
4. Create unit tests in `tests/services/test_new_service.py`
5. Use the service in handlers as needed

## Best Practices

1. **Single Responsibility**: Each service should have a single responsibility
2. **Error Handling**: All service functions should handle errors gracefully
3. **Return Values**: Service functions should return meaningful values, even in error cases
4. **Documentation**: Document each service function with docstrings
5. **Testing**: Write unit tests for each service function
6. **Imports**: Import services only where they are needed to avoid circular imports
7. **Logging**: Use logging to track service operations and errors

By following these guidelines, you'll maintain a clean, modular, and testable codebase.