"""
Tests for the bot_texts module.
"""
from unittest.mock import MagicMock, patch

import pytest

import dynamo_bot_texts


# Create a mock DoesNotExist exception
class MockDoesNotExist(Exception):
    pass


@pytest.fixture
def mock_bot_text_model():
    """Mock for BotTextModel."""
    with patch('dynamo_models.BotTextModel') as mock:
        # Set up DoesNotExist as a class attribute
        mock.DoesNotExist = MockDoesNotExist

        # Mock exists method
        mock.exists.return_value = True

        # Create a mock text object
        text_obj = MagicMock()
        text_obj.key = "test_key"
        text_obj.text = "Test text {param}"
        text_obj.description = "Test description"

        # Mock get method to return the text object
        mock.get.return_value = text_obj

        # Mock get_text method
        mock.get_text.return_value = "Test text value"

        # Mock get_all_texts method
        mock.get_all_texts.return_value = {
            "key1": "Text 1",
            "key2": "Text 2"
        }

        # Mock update_text method
        mock.update_text.return_value = True

        # Mock create_text method
        mock.create_text.return_value = text_obj

        yield mock


def test_get_text(mock_bot_text_model):
    """Test getting text by key."""
    # Set up the mock to return a formatted text
    formatted_text = "Test text value with param"
    mock_bot_text_model.get_text.return_value = formatted_text

    # Call the function
    with patch('dynamo_bot_texts.BotTextModel', mock_bot_text_model):
        text = dynamo_bot_texts.get_text("test_key", param="value")

    # Check that the mock was called correctly
    mock_bot_text_model.get_text.assert_called_once_with("test_key", param="value")

    # Check the result
    assert text == formatted_text


def test_get_text_not_found(mock_bot_text_model):
    """Test getting text that doesn't exist."""
    # Set up the mock to raise DoesNotExist
    mock_bot_text_model.get_text.side_effect = MockDoesNotExist("Text not found")

    # Call the function
    with patch('dynamo_bot_texts.BotTextModel', mock_bot_text_model):
        text = dynamo_bot_texts.get_text("nonexistent_key")

    # Check the result
    assert "nonexistent_key" in text


def test_get_all_texts(mock_bot_text_model):
    """Test getting all texts."""
    # Set up the mock to return a dictionary of texts
    expected_texts = {
        "key1": "Text 1",
        "key2": "Text 2"
    }
    mock_bot_text_model.get_all_texts.return_value = expected_texts

    # Call the function
    with patch('dynamo_bot_texts.BotTextModel', mock_bot_text_model):
        texts = dynamo_bot_texts.get_all_texts()

    # Check that the mock was called
    mock_bot_text_model.get_all_texts.assert_called_once()

    # Check the result
    assert texts == expected_texts


def test_update_text(mock_bot_text_model):
    """Test updating text."""
    # Set up the mock to return True
    mock_bot_text_model.update_text.return_value = True

    # Call the function
    with patch('dynamo_bot_texts.BotTextModel', mock_bot_text_model):
        result = dynamo_bot_texts.update_text("test_key", "New text")

    # Check that the mock was called correctly
    mock_bot_text_model.update_text.assert_called_once_with("test_key", "New text")

    # Check the result
    assert result is True


def test_update_text_not_found(mock_bot_text_model):
    """Test updating text that doesn't exist."""
    # Set up the mock to return False
    mock_bot_text_model.update_text.return_value = False

    # Call the function
    with patch('dynamo_bot_texts.BotTextModel', mock_bot_text_model):
        result = dynamo_bot_texts.update_text("nonexistent_key", "New text")

    # Check that the mock was called correctly
    mock_bot_text_model.update_text.assert_called_once_with("nonexistent_key", "New text")

    # Check the result
    assert result is False


def test_create_text(mock_bot_text_model):
    """Test creating new text."""
    # Set up the mock to return a text object
    text_obj = MagicMock()
    mock_bot_text_model.create_text.return_value = text_obj

    # Call the function
    with patch('dynamo_bot_texts.BotTextModel', mock_bot_text_model):
        result = dynamo_bot_texts.create_text("new_key", "New text", "Description")

    # Check that the mock was called correctly
    mock_bot_text_model.create_text.assert_called_once_with("new_key", "New text", "Description")

    # Check the result
    assert result is True
