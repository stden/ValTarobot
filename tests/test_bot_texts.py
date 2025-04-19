"""
Tests for the bot_texts module.
"""
import pytest
from unittest.mock import patch, MagicMock
import json
import os

import dynamo_bot_texts
from dynamo_models import BotTextModel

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

def test_load_default_texts(monkeypatch, tmp_path):
    """Test loading default texts."""
    # Create a temporary file with test data
    test_data = {
        "test_key": "Test value",
        "another_key": "Another value"
    }
    temp_file = tmp_path / "test_default_texts.json"
    with open(temp_file, 'w', encoding='utf-8') as f:
        json.dump(test_data, f)

    # Mock os.path.exists and open to use our test file
    monkeypatch.setattr(os.path, "exists", lambda path: True)
    monkeypatch.setattr("builtins.open", lambda path, mode, encoding=None: open(temp_file, mode, encoding=encoding))

    # Call the function
    result = dynamo_bot_texts.load_default_texts()

    # Check the result
    assert result == test_data
    assert "test_key" in result
    assert result["test_key"] == "Test value"

def test_populate_bot_texts(mock_bot_text_model):
    """Test populating bot texts."""
    # Mock load_default_texts to return test data
    test_texts = {
        "key1": "Text 1",
        "key2": "Text 2"
    }
    with patch('dynamo_bot_texts.load_default_texts', return_value=test_texts):
        # Mock BotTextModel.get to raise DoesNotExist for all keys
        mock_bot_text_model.get.side_effect = BotTextModel.DoesNotExist()

        # Call the function
        result = dynamo_bot_texts.populate_bot_texts()

        # Check that BotTextModel was called for each key
        assert mock_bot_text_model.call_count == 2
        assert result is True
