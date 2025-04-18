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
    # Mock the function to raise an exception
    with patch('services.message_service.logger.error') as mock_logger:
        # Call the function with a parameter that would cause an error
        # (this is a bit artificial since the function is a placeholder)
        result = get_user_messages("invalid_id")
        
        # Check that the error was logged
        assert mock_logger.called
        
        # Check the returned value
        assert result == []

def test_get_chat_history():
    """Test getting chat history."""
    # Since this is a placeholder function that returns an empty list,
    # we'll just test that it returns an empty list
    result = get_chat_history(123456789)
    assert result == []

def test_get_chat_history_error():
    """Test getting chat history when an error occurs."""
    # Mock the function to raise an exception
    with patch('services.message_service.logger.error') as mock_logger:
        # Call the function with a parameter that would cause an error
        # (this is a bit artificial since the function is a placeholder)
        result = get_chat_history("invalid_id")
        
        # Check that the error was logged
        assert mock_logger.called
        
        # Check the returned value
        assert result == []