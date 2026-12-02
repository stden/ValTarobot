"""
Unit tests for the card_service module.
"""
from unittest.mock import patch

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


@patch('services.card_service.get_random_card_data', return_value=(
    {
        'id': 1,
        'name': 'The Fool',
        'description': 'The Fool represents new beginnings, faith in the future, and innocence.',
        'upright_meaning': 'Beginnings, innocence, spontaneity, a free spirit',
        'reversed_meaning': 'Holding back, recklessness, risk-taking',
        'image_url': 'https://example.com/fool.jpg'
    },
    False))
def test_get_random_card(mock_get_random_card):
    """Test the get_random_card function."""
    card, is_reversed = get_random_card()
    mock_get_random_card.assert_called_once()
    assert card['id'] == 1
    assert is_reversed is False


@patch('services.card_service.CardModel.get_card_by_id', return_value=SAMPLE_CARD)
def test_get_card_by_id(mock_get_card_by_id):
    """Test the get_card_by_id function."""
    card = get_card_by_id(1)
    mock_get_card_by_id.assert_called_once_with(1)
    assert card == SAMPLE_CARD


@patch('services.card_service.get_random_card', return_value=(SAMPLE_CARD, False))
@patch('services.card_service.update_or_create_user_reading_date')
@patch('services.card_service.check_daily_card_availability', return_value=(True, None))
def test_get_daily_card(mock_check_availability, mock_update, mock_get_random_card):
    """Test the get_daily_card function."""
    daily_card = get_daily_card(123456789)
    mock_check_availability.assert_called_once_with(123456789)
    mock_get_random_card.assert_called_once()
    mock_update.assert_called_once_with(123456789)
    assert daily_card is not None
    assert daily_card['card'] == SAMPLE_CARD
    assert daily_card['is_reversed'] is False


@patch('services.storage_service.get_user')
def test_check_daily_card_availability(mock_get_user):
    """Test the check_daily_card_availability function.

    Note: Currently this always returns True because last_daily_reading
    field is not yet implemented in PostgreSQL User model.
    """
    # Test when user exists - should return True (stub implementation)
    mock_get_user.return_value = {'id': 123456789}
    result, time_until = check_daily_card_availability(123456789)
    assert result is True
    assert time_until is None

    # Test when user doesn't exist - should return True
    mock_get_user.return_value = None
    result, time_until = check_daily_card_availability(123456789)
    assert result is True
    assert time_until is None
