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
    # Mock the init_dynamodb function
    with patch('services.storage_service.init_dynamodb') as mock_init:
        # Set up the mock to return True
        mock_init.return_value = True
        
        # Call the function
        result = initialize_database()
        
        # Check that the mock was called
        mock_init.assert_called_once()
        
        # Check the returned value
        assert result is True

def test_initialize_database_error():
    """Test the initialize_database function when an error occurs."""
    # Mock the init_dynamodb function to raise an exception
    with patch('services.storage_service.init_dynamodb') as mock_init:
        mock_init.side_effect = Exception("Database initialization error")
        
        # Call the function
        result = initialize_database()
        
        # Check that the mock was called
        mock_init.assert_called_once()
        
        # Check the returned value
        assert result is False

def test_get_text():
    """Test the get_text function."""
    # Mock the BotTextModel.get_text method
    with patch('services.storage_service.BotTextModel.get_text') as mock_get_text:
        # Set up the mock to return a formatted text
        mock_get_text.return_value = "Hello, John!"
        
        # Call the function
        result = get_text('greeting', name="John")
        
        # Check that the mock was called with the correct arguments
        mock_get_text.assert_called_once_with('greeting', name="John")
        
        # Check the returned value
        assert result == "Hello, John!"

def test_get_text_error():
    """Test the get_text function when an error occurs."""
    # Mock the BotTextModel.get_text method to raise an exception
    with patch('services.storage_service.BotTextModel.get_text') as mock_get_text:
        mock_get_text.side_effect = Exception("Text retrieval error")
        
        # Call the function
        result = get_text('greeting', name="John")
        
        # Check that the mock was called with the correct arguments
        mock_get_text.assert_called_once_with('greeting', name="John")
        
        # Check the returned value
        assert result == "Missing text: greeting"

def test_get_all_texts():
    """Test the get_all_texts function."""
    # Mock the BotTextModel.get_all_texts method
    with patch('services.storage_service.BotTextModel.get_all_texts') as mock_get_all:
        # Set up the mock to return a dictionary of texts
        mock_get_all.return_value = SAMPLE_TEXTS
        
        # Call the function
        result = get_all_texts()
        
        # Check that the mock was called
        mock_get_all.assert_called_once()
        
        # Check the returned value
        assert result == SAMPLE_TEXTS

def test_get_all_texts_error():
    """Test the get_all_texts function when an error occurs."""
    # Mock the BotTextModel.get_all_texts method to raise an exception
    with patch('services.storage_service.BotTextModel.get_all_texts') as mock_get_all:
        mock_get_all.side_effect = Exception("Text retrieval error")
        
        # Call the function
        result = get_all_texts()
        
        # Check that the mock was called
        mock_get_all.assert_called_once()
        
        # Check the returned value
        assert result == {}

def test_update_text():
    """Test the update_text function."""
    # Mock the BotTextModel.update_text method
    with patch('services.storage_service.BotTextModel.update_text') as mock_update:
        # Set up the mock to return True
        mock_update.return_value = True
        
        # Call the function
        result = update_text('greeting', 'Hello, {name}!')
        
        # Check that the mock was called with the correct arguments
        mock_update.assert_called_once_with('greeting', 'Hello, {name}!')
        
        # Check the returned value
        assert result is True

def test_update_text_error():
    """Test the update_text function when an error occurs."""
    # Mock the BotTextModel.update_text method to raise an exception
    with patch('services.storage_service.BotTextModel.update_text') as mock_update:
        mock_update.side_effect = Exception("Text update error")
        
        # Call the function
        result = update_text('greeting', 'Hello, {name}!')
        
        # Check that the mock was called with the correct arguments
        mock_update.assert_called_once_with('greeting', 'Hello, {name}!')
        
        # Check the returned value
        assert result is False

def test_create_text():
    """Test the create_text function."""
    # Mock the BotTextModel.create_text method
    with patch('services.storage_service.BotTextModel.create_text') as mock_create:
        # Set up the mock to return a text object
        text_obj = MagicMock()
        mock_create.return_value = text_obj
        
        # Call the function
        result = create_text('greeting', 'Hello, {name}!', 'A greeting message')
        
        # Check that the mock was called with the correct arguments
        mock_create.assert_called_once_with('greeting', 'Hello, {name}!', 'A greeting message')
        
        # Check the returned value
        assert result is True

def test_create_text_error():
    """Test the create_text function when an error occurs."""
    # Mock the BotTextModel.create_text method to raise an exception
    with patch('services.storage_service.BotTextModel.create_text') as mock_create:
        mock_create.side_effect = Exception("Text creation error")
        
        # Call the function
        result = create_text('greeting', 'Hello, {name}!', 'A greeting message')
        
        # Check that the mock was called with the correct arguments
        mock_create.assert_called_once_with('greeting', 'Hello, {name}!', 'A greeting message')
        
        # Check the returned value
        assert result is False

def test_create_reading():
    """Test the create_reading function."""
    # Mock the ReadingModel.create_reading method
    with patch('services.storage_service.ReadingModel.create_reading') as mock_create:
        # Set up the mock to return a reading object
        reading = MagicMock()
        reading.id = '12345'
        mock_create.return_value = reading
        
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
        
        # Call the function
        result = create_reading(
            telegram_id=123456789,
            layout_type='three',
            cards=cards,
            question='What does my future hold?',
            interpretation='This is an interpretation.'
        )
        
        # Check that the mock was called with the correct arguments
        mock_create.assert_called_once_with(
            telegram_id=123456789,
            layout_type='three',
            cards=cards,
            question='What does my future hold?',
            interpretation='This is an interpretation.'
        )
        
        # Check the returned value
        assert result == '12345'

def test_create_reading_error():
    """Test the create_reading function when an error occurs."""
    # Mock the ReadingModel.create_reading method to raise an exception
    with patch('services.storage_service.ReadingModel.create_reading') as mock_create:
        mock_create.side_effect = Exception("Reading creation error")
        
        # Sample cards data
        cards = [
            {
                'card_id': 1,
                'name': 'The Fool',
                'position': 'past',
                'is_reversed': False
            }
        ]
        
        # Call the function
        result = create_reading(
            telegram_id=123456789,
            layout_type='single',
            cards=cards
        )
        
        # Check that the mock was called with the correct arguments
        mock_create.assert_called_once_with(
            telegram_id=123456789,
            layout_type='single',
            cards=cards,
            question=None,
            interpretation=None
        )
        
        # Check the returned value
        assert result is None

def test_get_user_readings():
    """Test the get_user_readings function."""
    # Mock the ReadingModel.get_user_readings method
    with patch('services.storage_service.ReadingModel.get_user_readings') as mock_get:
        # Create mock reading objects
        reading1 = MagicMock()
        reading1.id = '12345'
        reading1.layout_type = 'three'
        reading1.timestamp = '2023-01-01T12:00:00'
        reading1.question = 'What does my future hold?'
        reading1.cards = [
            MagicMock(card_id=1, name='The Fool', position='past', is_reversed=False),
            MagicMock(card_id=2, name='The Magician', position='present', is_reversed=True),
            MagicMock(card_id=3, name='The High Priestess', position='future', is_reversed=False)
        ]
        reading1.interpretation = 'This is an interpretation.'
        
        # Set up the mock to return a list of readings
        mock_get.return_value = [reading1]
        
        # Call the function
        result = get_user_readings(123456789, 10)
        
        # Check that the mock was called with the correct arguments
        mock_get.assert_called_once_with(123456789, 10)
        
        # Check the returned value
        assert len(result) == 1
        assert result[0]['id'] == '12345'
        assert result[0]['layout_type'] == 'three'
        assert len(result[0]['cards']) == 3

def test_get_user_readings_error():
    """Test the get_user_readings function when an error occurs."""
    # Mock the ReadingModel.get_user_readings method to raise an exception
    with patch('services.storage_service.ReadingModel.get_user_readings') as mock_get:
        mock_get.side_effect = Exception("Reading retrieval error")
        
        # Call the function
        result = get_user_readings(123456789, 10)
        
        # Check that the mock was called with the correct arguments
        mock_get.assert_called_once_with(123456789, 10)
        
        # Check the returned value
        assert result == []