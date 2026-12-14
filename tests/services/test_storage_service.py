"""
Unit tests for the storage_service module.
"""
import pytest
from unittest.mock import patch, MagicMock

from services.storage_service import (
    initialize_database,
    get_text,
    get_all_texts,
    update_text,
    create_text,
    create_reading,
    get_user_readings
)

# Sample text data for testing
SAMPLE_TEXTS = {
    'greeting': 'Hello, {name}!',
    'farewell': 'Goodbye, {name}!',
    'error': 'An error occurred: {error}'
}

# Sample reading data for testing
SAMPLE_READING = {
    'id': '12345',
    'layout_type': 'three',
    'timestamp': '2023-01-01T12:00:00',
    'question': 'What does my future hold?',
    'cards': [
        {
            'card_id': 1,
            'name': 'The Fool',
            'position': 'past',
            'is_reversed': False
        },
        {
            'card_id': 2,
            'name': 'The Magician',
            'position': 'present',
            'is_reversed': True
        },
        {
            'card_id': 3,
            'name': 'The High Priestess',
            'position': 'future',
            'is_reversed': False
        }
    ],
    'interpretation': 'This is an interpretation of the reading.'
}

def test_initialize_database():
    """Test the initialize_database function."""
    # Mock the database adapter
    mock_adapter = MagicMock()
    mock_adapter.initialize_database.return_value = True

    with patch('services.storage_service._get_db_adapter', return_value=mock_adapter):
        # Call the function
        result = initialize_database()

        # Check that the mock was called
        mock_adapter.initialize_database.assert_called_once()

        # Check the returned value
        assert result is True

def test_initialize_database_error():
    """Test the initialize_database function when an error occurs."""
    # Mock the database adapter to return False
    mock_adapter = MagicMock()
    mock_adapter.initialize_database.return_value = False

    with patch('services.storage_service._get_db_adapter', return_value=mock_adapter):
        # Call the function
        result = initialize_database()

        # Check that the mock was called
        mock_adapter.initialize_database.assert_called_once()

        # Check the returned value
        assert result is False

def test_get_text():
    """Test the get_text function."""
    # Mock the database adapter
    mock_adapter = MagicMock()
    mock_adapter.get_text.return_value = "Hello, John!"

    with patch('services.storage_service._get_db_adapter', return_value=mock_adapter):
        # Call the function
        result = get_text('greeting', name="John")

        # Check that the mock was called with the correct arguments
        mock_adapter.get_text.assert_called_once_with('greeting', name="John")

        # Check the returned value
        assert result == "Hello, John!"

def test_get_text_error():
    """Test the get_text function when an error occurs."""
    # Mock the database adapter to return error text
    mock_adapter = MagicMock()
    mock_adapter.get_text.return_value = "Missing text: greeting"

    with patch('services.storage_service._get_db_adapter', return_value=mock_adapter):
        # Call the function
        result = get_text('greeting', name="John")

        # Check that the mock was called with the correct arguments
        mock_adapter.get_text.assert_called_once_with('greeting', name="John")

        # Check the returned value
        assert result == "Missing text: greeting"

def test_get_all_texts():
    """Test the get_all_texts function."""
    # Mock the database adapter
    mock_adapter = MagicMock()
    mock_adapter.get_all_texts.return_value = SAMPLE_TEXTS

    with patch('services.storage_service._get_db_adapter', return_value=mock_adapter):
        # Call the function
        result = get_all_texts()

        # Check that the mock was called
        mock_adapter.get_all_texts.assert_called_once()

        # Check the returned value
        assert result == SAMPLE_TEXTS

def test_get_all_texts_error():
    """Test the get_all_texts function when an error occurs."""
    # Mock the database adapter to return empty dict
    mock_adapter = MagicMock()
    mock_adapter.get_all_texts.return_value = {}

    with patch('services.storage_service._get_db_adapter', return_value=mock_adapter):
        # Call the function
        result = get_all_texts()

        # Check that the mock was called
        mock_adapter.get_all_texts.assert_called_once()

        # Check the returned value
        assert result == {}

def test_update_text():
    """Test the update_text function."""
    # Mock the database adapter
    mock_adapter = MagicMock()
    mock_adapter.update_text.return_value = True

    with patch('services.storage_service._get_db_adapter', return_value=mock_adapter):
        # Call the function
        result = update_text('greeting', 'Hello, {name}!')

        # Check that the mock was called with the correct arguments
        mock_adapter.update_text.assert_called_once_with('greeting', 'Hello, {name}!')

        # Check the returned value
        assert result is True

def test_update_text_error():
    """Test the update_text function when an error occurs."""
    # Mock the database adapter to return False
    mock_adapter = MagicMock()
    mock_adapter.update_text.return_value = False

    with patch('services.storage_service._get_db_adapter', return_value=mock_adapter):
        # Call the function
        result = update_text('greeting', 'Hello, {name}!')

        # Check that the mock was called with the correct arguments
        mock_adapter.update_text.assert_called_once_with('greeting', 'Hello, {name}!')

        # Check the returned value
        assert result is False

def test_create_text():
    """Test the create_text function."""
    # Mock the database adapter
    mock_adapter = MagicMock()
    mock_adapter.create_text.return_value = True

    with patch('services.storage_service._get_db_adapter', return_value=mock_adapter):
        # Call the function
        result = create_text('greeting', 'Hello, {name}!', 'A greeting message')

        # Check that the mock was called with the correct arguments
        mock_adapter.create_text.assert_called_once_with('greeting', 'Hello, {name}!', 'A greeting message')

        # Check the returned value
        assert result is True

def test_create_text_error():
    """Test the create_text function when an error occurs."""
    # Mock the database adapter to return False
    mock_adapter = MagicMock()
    mock_adapter.create_text.return_value = False

    with patch('services.storage_service._get_db_adapter', return_value=mock_adapter):
        # Call the function
        result = create_text('greeting', 'Hello, {name}!', 'A greeting message')

        # Check that the mock was called with the correct arguments
        mock_adapter.create_text.assert_called_once_with('greeting', 'Hello, {name}!', 'A greeting message')

        # Check the returned value
        assert result is False

def test_create_reading():
    """Test the create_reading function."""
    # Mock the database adapter
    mock_adapter = MagicMock()
    mock_adapter.create_reading.return_value = '12345'

    # Sample cards data
    cards = [
        {
            'card_id': 1,
            'name': 'The Fool',
            'position': 'past',
            'is_reversed': False
        },
        {
            'card_id': 2,
            'name': 'The Magician',
            'position': 'present',
            'is_reversed': True
        }
    ]

    with patch('services.storage_service._get_db_adapter', return_value=mock_adapter):
        # Call the function
        result = create_reading(
            telegram_id=123456789,
            layout_type='three',
            cards=cards,
            question='What does my future hold?',
            interpretation='This is an interpretation.'
        )

        # Check that the mock was called with the correct arguments
        mock_adapter.create_reading.assert_called_once_with(
            123456789,
            'three',
            cards,
            'What does my future hold?',
            'This is an interpretation.'
        )

        # Check the returned value
        assert result == '12345'

def test_create_reading_error():
    """Test the create_reading function when an error occurs."""
    # Mock the database adapter to return None
    mock_adapter = MagicMock()
    mock_adapter.create_reading.return_value = None

    # Sample cards data
    cards = [
        {
            'card_id': 1,
            'name': 'The Fool',
            'position': 'past',
            'is_reversed': False
        }
    ]

    with patch('services.storage_service._get_db_adapter', return_value=mock_adapter):
        # Call the function
        result = create_reading(
            telegram_id=123456789,
            layout_type='single',
            cards=cards
        )

        # Check that the mock was called with the correct arguments
        mock_adapter.create_reading.assert_called_once_with(
            123456789,
            'single',
            cards,
            None,
            None
        )

        # Check the returned value
        assert result is None

def test_get_user_readings():
    """Test the get_user_readings function."""
    # Mock the database adapter
    mock_adapter = MagicMock()
    mock_adapter.get_user_readings.return_value = [
        {
            'id': '12345',
            'layout_type': 'three',
            'timestamp': '2023-01-01T12:00:00',
            'question': 'What does my future hold?',
            'cards': [
                {'card_id': 1, 'name': 'The Fool', 'position': 'past', 'is_reversed': False},
                {'card_id': 2, 'name': 'The Magician', 'position': 'present', 'is_reversed': True},
                {'card_id': 3, 'name': 'The High Priestess', 'position': 'future', 'is_reversed': False}
            ],
            'interpretation': 'This is an interpretation.'
        }
    ]

    with patch('services.storage_service._get_db_adapter', return_value=mock_adapter):
        # Call the function
        result = get_user_readings(123456789, 10)

        # Check that the mock was called with the correct arguments
        mock_adapter.get_user_readings.assert_called_once_with(123456789, 10)

        # Check the returned value
        assert len(result) == 1
        assert result[0]['id'] == '12345'
        assert result[0]['layout_type'] == 'three'
        assert len(result[0]['cards']) == 3

def test_get_user_readings_error():
    """Test the get_user_readings function when an error occurs."""
    # Mock the database adapter to return empty list
    mock_adapter = MagicMock()
    mock_adapter.get_user_readings.return_value = []

    with patch('services.storage_service._get_db_adapter', return_value=mock_adapter):
        # Call the function
        result = get_user_readings(123456789, 10)

        # Check that the mock was called with the correct arguments
        mock_adapter.get_user_readings.assert_called_once_with(123456789, 10)

        # Check the returned value
        assert result == []
