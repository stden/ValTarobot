"""
Unit tests for the card_service module.
"""
import pytest
from unittest.mock import patch, MagicMock
from datetime import datetime, timedelta, timezone

# Импортируем наш setup для тестов в самом начале
import test_setup

from services.card_service import (
    get_random_card,
    get_card_by_id,
    get_daily_card,
    check_daily_card_availability
)

# Sample card data for testing
SAMPLE_CARD = {
    'id': 1,
    'name': 'The Fool',
    'description': 'The Fool represents new beginnings, faith in the future, and innocence.',
    'upright_meaning': 'Beginnings, innocence, spontaneity, a free spirit',
    'reversed_meaning': 'Holding back, recklessness, risk-taking',
    'image_url': 'https://example.com/fool.jpg'
}

@pytest.fixture
def mock_user_model():
    """Create a mock UserModel for testing."""
    user = MagicMock()
    user.telegram_id = 123456789
    user.last_reading_date = None
    user.can_read_daily = True
    return user

@pytest.fixture
def mock_card_model():
    """Create a mock CardModel for testing."""
    card = MagicMock()
    card.id = SAMPLE_CARD['id']
    card.name = SAMPLE_CARD['name']
    card.description = SAMPLE_CARD['description']
    card.upright_meaning = SAMPLE_CARD['upright_meaning']
    card.reversed_meaning = SAMPLE_CARD['reversed_meaning']
    card.image_url = SAMPLE_CARD['image_url']
    return card

def test_get_random_card():
    """Test the get_random_card function."""
    # Mock the get_random_card_data function
    with patch('services.card_service.get_random_card_data') as mock_get_random_card:
        # Set up the mock to return a sample card and orientation
        mock_get_random_card.return_value = (SAMPLE_CARD, False)
        
        # Call the function
        card, is_reversed = get_random_card()
        
        # Check that the mock was called
        mock_get_random_card.assert_called_once()
        
        # Check the returned values
        assert card == SAMPLE_CARD
        assert is_reversed is False

def test_get_card_by_id(mock_card_model):
    """Test the get_card_by_id function."""
    # Mock the CardModel.get_card_by_id method
    with patch('services.card_service.CardModel.get_card_by_id') as mock_get_card:
        # Set up the mock to return a sample card
        mock_get_card.return_value = mock_card_model
        
        # Call the function
        card = get_card_by_id(1)
        
        # Check that the mock was called with the correct ID
        mock_get_card.assert_called_once_with(1)
        
        # Check the returned card
        assert card['id'] == SAMPLE_CARD['id']
        assert card['name'] == SAMPLE_CARD['name']
        assert card['description'] == SAMPLE_CARD['description']
        assert card['upright_meaning'] == SAMPLE_CARD['upright_meaning']
        assert card['reversed_meaning'] == SAMPLE_CARD['reversed_meaning']
        assert card['image_url'] == SAMPLE_CARD['image_url']

def test_get_card_by_id_not_found():
    """Test the get_card_by_id function when the card is not found."""
    # Mock the CardModel.get_card_by_id method
    with patch('services.card_service.CardModel.get_card_by_id') as mock_get_card:
        # Set up the mock to return None
        mock_get_card.return_value = None
        
        # Call the function
        card = get_card_by_id(999)
        
        # Check that the mock was called with the correct ID
        mock_get_card.assert_called_once_with(999)
        
        # Check that None was returned
        assert card is None

def test_get_daily_card(mock_user_model):
    """Test the get_daily_card function."""
    # Mock the UserModel.get method
    with patch('services.card_service.UserModel.get') as mock_get_user:
        # Set up the mock to return a sample user
        mock_get_user.return_value = mock_user_model
        
        # Mock the get_random_card function
        with patch('services.card_service.get_random_card') as mock_get_random_card:
            # Set up the mock to return a sample card and orientation
            mock_get_random_card.return_value = (SAMPLE_CARD, True)
            
            # Call the function
            result = get_daily_card(123456789)
            
            # Check that the mocks were called
            mock_get_user.assert_called_once_with(123456789)
            mock_get_random_card.assert_called_once()
            
            # Check that the user's last_reading_date was updated
            assert mock_user_model.last_reading_date is not None
            assert mock_user_model.save.called
            
            # Check the returned result
            assert result['card'] == SAMPLE_CARD
            assert result['is_reversed'] is True

def test_get_daily_card_already_read(mock_user_model):
    """Test the get_daily_card function when the user has already read today."""
    # Set up the mock user to have already read today
    mock_user_model.can_read_daily = False
    
    # Mock the UserModel.get method
    with patch('services.card_service.UserModel.get') as mock_get_user:
        # Set up the mock to return the sample user
        mock_get_user.return_value = mock_user_model
        
        # Call the function
        result = get_daily_card(123456789)
        
        # Check that the mock was called
        mock_get_user.assert_called_once_with(123456789)
        
        # Check that None was returned
        assert result is None

def test_check_daily_card_availability_available(mock_user_model):
    """Test the check_daily_card_availability function when a card is available."""
    # Mock the UserModel.get method
    with patch('services.card_service.UserModel.get') as mock_get_user:
        # Set up the mock to return a sample user with no last_reading_date
        mock_get_user.return_value = mock_user_model
        
        # Call the function
        can_read, time_until = check_daily_card_availability(123456789)
        
        # Check that the mock was called
        mock_get_user.assert_called_once_with(123456789)
        
        # Check the returned values
        assert can_read is True
        assert time_until is None

def test_check_daily_card_availability_unavailable(mock_user_model):
    """Test the check_daily_card_availability function when a card is unavailable."""
    # Set up the mock user to have read recently
    now = datetime.now(timezone.utc)
    mock_user_model.last_reading_date = now - timedelta(hours=12)  # 12 hours ago
    
    # Mock the UserModel.get method
    with patch('services.card_service.UserModel.get') as mock_get_user:
        # Set up the mock to return the sample user
        mock_get_user.return_value = mock_user_model
        
        # Call the function
        can_read, time_until = check_daily_card_availability(123456789)
        
        # Check that the mock was called
        mock_get_user.assert_called_once_with(123456789)
        
        # Check the returned values
        assert can_read is False
        assert time_until is not None
        assert "h" in time_until  # Should contain hours
        assert "m" in time_until  # Should contain minutes
