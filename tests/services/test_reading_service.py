"""
Unit tests for the reading_service module.
"""
from unittest.mock import MagicMock, patch
import pytest

from services.reading_service import (
    create_reading,
    get_user_readings,
    get_reading
)


@pytest.fixture
def sample_cards():
    """Sample cards data for testing."""
    return [
        {'card_id': 1, 'name': 'The Fool', 'position': 1, 'is_reversed': False},
        {'card_id': 2, 'name': 'The Magician', 'position': 2, 'is_reversed': True},
        {'card_id': 3, 'name': 'The High Priestess', 'position': 3, 'is_reversed': False}
    ]


@pytest.fixture
def mock_card_map():
    """Create mock CardMap objects."""
    def _create_card_map(card_data):
        card = MagicMock()
        card.card_id = card_data['card_id']
        card.name = card_data['name']
        card.position = card_data['position']
        card.is_reversed = card_data['is_reversed']
        return card
    return _create_card_map


@pytest.fixture
def mock_reading(sample_cards, mock_card_map):
    """Create a mock ReadingModel for testing."""
    reading = MagicMock()
    reading.id = "reading_123"
    reading.telegram_id = 123456789
    reading.layout_type = "three_card"
    reading.timestamp = "2025-01-01T12:00:00"
    reading.question = "What does the future hold?"
    reading.interpretation = "The cards suggest growth and change."
    reading.cards = [mock_card_map(card) for card in sample_cards]
    return reading


class TestCreateReading:
    """Tests for create_reading function."""

    @patch('services.reading_service.ReadingModel')
    def test_create_reading_success(self, mock_model, sample_cards):
        """Test creating a reading successfully."""
        mock_reading = MagicMock()
        mock_reading.id = "reading_123"
        mock_model.create_reading.return_value = mock_reading

        result = create_reading(
            telegram_id=123456789,
            layout_type="three_card",
            cards=sample_cards,
            question="Test question",
            interpretation="Test interpretation"
        )

        assert result == "reading_123"
        mock_model.create_reading.assert_called_once_with(
            telegram_id=123456789,
            layout_type="three_card",
            cards=sample_cards,
            question="Test question",
            interpretation="Test interpretation"
        )

    @patch('services.reading_service.ReadingModel')
    def test_create_reading_without_optional_fields(self, mock_model, sample_cards):
        """Test creating a reading without question and interpretation."""
        mock_reading = MagicMock()
        mock_reading.id = "reading_456"
        mock_model.create_reading.return_value = mock_reading

        result = create_reading(
            telegram_id=123456789,
            layout_type="single",
            cards=sample_cards
        )

        assert result == "reading_456"
        mock_model.create_reading.assert_called_once_with(
            telegram_id=123456789,
            layout_type="single",
            cards=sample_cards,
            question=None,
            interpretation=None
        )

    @patch('services.reading_service.ReadingModel')
    def test_create_reading_failure(self, mock_model, sample_cards):
        """Test that create_reading returns None on failure."""
        mock_model.create_reading.return_value = None

        result = create_reading(
            telegram_id=123456789,
            layout_type="celtic_cross",
            cards=sample_cards
        )

        assert result is None

    @patch('services.reading_service.ReadingModel')
    def test_create_reading_exception(self, mock_model, sample_cards):
        """Test that create_reading handles exceptions gracefully."""
        mock_model.create_reading.side_effect = Exception("Database error")

        result = create_reading(
            telegram_id=123456789,
            layout_type="three_card",
            cards=sample_cards
        )

        assert result is None


class TestGetUserReadings:
    """Tests for get_user_readings function."""

    @patch('services.reading_service.ReadingModel')
    def test_get_user_readings_success(self, mock_model, mock_reading):
        """Test getting user readings successfully."""
        mock_model.get_user_readings.return_value = [mock_reading]

        result = get_user_readings(123456789, limit=10)

        assert len(result) == 1
        assert result[0]['id'] == "reading_123"
        # get_user_readings doesn't include telegram_id in result
        assert result[0]['layout_type'] == "three_card"
        assert result[0]['question'] == "What does the future hold?"
        assert len(result[0]['cards']) == 3
        assert result[0]['cards'][0]['name'] == 'The Fool'
        assert result[0]['interpretation'] == "The cards suggest growth and change."

        mock_model.get_user_readings.assert_called_once_with(123456789, 10)

    @patch('services.reading_service.ReadingModel')
    def test_get_user_readings_custom_limit(self, mock_model, mock_reading):
        """Test getting user readings with custom limit."""
        mock_model.get_user_readings.return_value = [mock_reading, mock_reading]

        result = get_user_readings(123456789, limit=5)

        assert len(result) == 2
        mock_model.get_user_readings.assert_called_once_with(123456789, 5)

    @patch('services.reading_service.ReadingModel')
    def test_get_user_readings_empty(self, mock_model):
        """Test getting user readings when none exist."""
        mock_model.get_user_readings.return_value = []

        result = get_user_readings(123456789)

        assert result == []

    @patch('services.reading_service.ReadingModel')
    def test_get_user_readings_exception(self, mock_model):
        """Test that get_user_readings handles exceptions gracefully."""
        mock_model.get_user_readings.side_effect = Exception("Database error")

        result = get_user_readings(123456789)

        assert result == []


class TestGetReading:
    """Tests for get_reading function."""

    @patch('services.reading_service.ReadingModel')
    def test_get_reading_success(self, mock_model, mock_reading):
        """Test getting a specific reading successfully."""
        mock_model.get.return_value = mock_reading

        result = get_reading("reading_123")

        assert result is not None
        assert result['id'] == "reading_123"
        assert result['telegram_id'] == 123456789
        assert result['layout_type'] == "three_card"
        assert result['question'] == "What does the future hold?"
        assert len(result['cards']) == 3
        assert result['cards'][0]['card_id'] == 1
        assert result['cards'][0]['name'] == 'The Fool'
        assert result['cards'][0]['is_reversed'] is False
        assert result['interpretation'] == "The cards suggest growth and change."

        mock_model.get.assert_called_once_with("reading_123")

    @patch('services.reading_service.ReadingModel')
    def test_get_reading_not_found(self, mock_model):
        """Test getting a non-existent reading."""
        mock_model.DoesNotExist = Exception
        mock_model.get.side_effect = mock_model.DoesNotExist

        result = get_reading("nonexistent_id")

        assert result is None

    @patch('services.reading_service.ReadingModel')
    def test_get_reading_exception(self, mock_model):
        """Test that get_reading handles exceptions gracefully."""
        # Create a proper exception class
        mock_model.DoesNotExist = type('DoesNotExist', (Exception,), {})
        # Use a different exception type that isn't DoesNotExist
        mock_model.get.side_effect = ValueError("Database error")

        result = get_reading("reading_123")

        assert result is None
