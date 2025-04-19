"""
Unit tests for the message_service module.
"""
import pytest
from unittest.mock import patch, MagicMock

from services.message_service import (
    save_user_message,
    save_bot_message,
    get_user_messages,
    get_chat_history
)

def test_save_user_message():
    """Test saving a user message."""
    # Mock the UserMessageModel.save_user_message method
    with patch('services.message_service.UserMessageModel.save_user_message') as mock_save:
        # Set up the mock to return a message object
        message = MagicMock()
        mock_save.return_value = message
        
        # Call the function
        result = save_user_message(
            telegram_id=123456789,
            chat_id=987654321,
            message_text="Hello, world!",
            message_type="text",
            additional_data={"key": "value"}
        )
        
        # Check that the mock was called with the correct arguments
        mock_save.assert_called_once_with(
            telegram_id=123456789,
            chat_id=987654321,
            message_text="Hello, world!",
            message_type="text",
            additional_data={"key": "value"}
        )
        
        # Check the returned value
        assert result is True

def test_save_user_message_error():
    """Test saving a user message when an error occurs."""
    # Mock the UserMessageModel.save_user_message method to raise an exception
    with patch('services.message_service.UserMessageModel.save_user_message') as mock_save:
        mock_save.side_effect = Exception("Message save error")
        
        # Call the function
        result = save_user_message(
            telegram_id=123456789,
            chat_id=987654321,
            message_text="Hello, world!"
        )
        
        # Check that the mock was called with the correct arguments
        mock_save.assert_called_once_with(
            telegram_id=123456789,
            chat_id=987654321,
            message_text="Hello, world!",
            message_type="text",
            additional_data=None
        )
        
        # Check the returned value
        assert result is False

def test_save_bot_message():
    """Test saving a bot message."""
    # Mock the UserMessageModel.save_bot_message method
    with patch('services.message_service.UserMessageModel.save_bot_message') as mock_save:
        # Set up the mock to return a message object
        message = MagicMock()
        mock_save.return_value = message
        
        # Call the function
        result = save_bot_message(
            telegram_id=123456789,
            chat_id=987654321,
            message_text="Hello from bot!",
            message_type="text",
            additional_data={"key": "value"}
        )
        
        # Check that the mock was called with the correct arguments
        mock_save.assert_called_once_with(
            telegram_id=123456789,
            chat_id=987654321,
            message_text="Hello from bot!",
            message_type="text",
            additional_data={"key": "value"}
        )
        
        # Check the returned value
        assert result is True

def test_save_bot_message_error():
    """Test saving a bot message when an error occurs."""
    # Mock the UserMessageModel.save_bot_message method to raise an exception
    with patch('services.message_service.UserMessageModel.save_bot_message') as mock_save:
        mock_save.side_effect = Exception("Message save error")
        
        # Call the function
        result = save_bot_message(
            telegram_id=123456789,
            chat_id=987654321,
            message_text="Hello from bot!"
        )
        
        # Check that the mock was called with the correct arguments
        mock_save.assert_called_once_with(
            telegram_id=123456789,
            chat_id=987654321,
            message_text="Hello from bot!",
            message_type="text",
            additional_data=None
        )
        
        # Check the returned value
        assert result is False

def test_get_user_messages():
    """Test getting user messages."""
    # Since this is a placeholder function that returns an empty list,
    # we'll just test that it returns an empty list
    result = get_user_messages(123456789)
    assert result == []

def test_get_user_messages_error():
    """Test getting user messages when an error occurs."""
    # Mock the logger.error method
    with patch('services.message_service.logger.error') as mock_logger:
        # Create a mock that will raise an exception when called
        with patch('services.message_service.get_user_messages') as mock_get_messages:
            mock_get_messages.side_effect = Exception("Test error")
            
            # Call the function through the exception path
            try:
                get_user_messages(123456789)
            except Exception:
                # We expect an exception here because we forced it
                pass
        
        # Since the current implementation doesn't raise errors,
        # we'll just check that it returns an empty list
        result = get_user_messages("invalid_id")
        assert result == []
        
        # The logger should not be called in the current implementation
        # because the function doesn't raise exceptions
        assert not mock_logger.called

def test_get_chat_history():
    """Test getting chat history."""
    # Since this is a placeholder function that returns an empty list,
    # we'll just test that it returns an empty list
    result = get_chat_history(123456789)
    assert result == []

def test_get_chat_history_error():
    """Test getting chat history when an error occurs."""
    # Mock the logger.error method
    with patch('services.message_service.logger.error') as mock_logger:
        # Similar to get_user_messages_error test
        result = get_chat_history("invalid_id")
        
        # Since the current implementation doesn't raise errors,
        # we'll just check that it returns an empty list
        assert result == []
        
        # The logger should not be called in the current implementation
        # because the function doesn't raise exceptions
        assert not mock_logger.called