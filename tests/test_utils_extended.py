import unittest
from unittest.mock import patch, MagicMock
from datetime import datetime, timedelta, timezone

from utils import (
    format_card_meaning,
    get_user_history,
    check_daily_reading,
    update_daily_reading,
    format_reading_time_until_next
)

class TestUtilsExtended(unittest.TestCase):
    """Extended tests for utility functions."""

    def setUp(self):
        """Set up test environment."""
        # Create mock objects
        self.mock_session = MagicMock()

        # Mock card
        self.mock_card = MagicMock()
        self.mock_card.name = "The Fool"
        self.mock_card.description = "New beginnings"
        self.mock_card.upright_meaning = "New beginnings, innocence"
        self.mock_card.reversed_meaning = "Recklessness, risk-taking"

        # Mock user
        self.mock_user = MagicMock()
        self.mock_user.id = 1

        # Mock readings
        self.mock_readings = [MagicMock() for _ in range(3)]
        for i, reading in enumerate(self.mock_readings):
            reading.id = i + 1
            reading.timestamp = datetime.now() - timedelta(days=i)
            reading.layout_type = "single" if i % 2 == 0 else "three"

    @patch('bot_texts.get_text')
    def test_format_card_meaning_upright(self, mock_get_text):
        """Test formatting upright card meaning."""
        # Setup
        mock_get_text.side_effect = lambda session, key, **kwargs: {
            "upright": "Upright",
            "card_full_format": f"{kwargs.get('name')} - {kwargs.get('orientation')}: {kwargs.get('meaning')}"
        }.get(key, f"Missing: {key}")

        # Execute
        result = format_card_meaning(self.mock_session, self.mock_card, False)

        # Assert
        self.assertEqual(result, "The Fool - Upright: New beginnings, innocence")
        mock_get_text.assert_any_call(self.mock_session, "upright")

    @patch('bot_texts.get_text')
    def test_format_card_meaning_reversed(self, mock_get_text):
        """Test formatting reversed card meaning."""
        # Setup
        mock_get_text.side_effect = lambda session, key, **kwargs: {
            "reversed": "Reversed",
            "card_full_format": f"{kwargs.get('name')} - {kwargs.get('orientation')}: {kwargs.get('meaning')}"
        }.get(key, f"Missing: {key}")

        # Execute
        result = format_card_meaning(self.mock_session, self.mock_card, True)

        # Assert
        self.assertEqual(result, "The Fool - Reversed: Recklessness, risk-taking")
        mock_get_text.assert_any_call(self.mock_session, "reversed")

    def test_get_user_history(self):
        """Test getting user reading history."""
        # Setup
        mock_query = MagicMock()
        mock_filter = MagicMock()
        mock_order = MagicMock()
        mock_limit = MagicMock()

        mock_limit.all.return_value = self.mock_readings
        mock_order.limit.return_value = mock_limit
        mock_filter.order_by.return_value = mock_order
        mock_query.filter_by.return_value = mock_filter
        self.mock_session.query.return_value = mock_query

        # Execute
        readings = get_user_history(self.mock_session, self.mock_user, limit=3)

        # Assert
        self.assertEqual(readings, self.mock_readings)
        mock_query.filter_by.assert_called_once()

    def test_get_user_history_empty(self):
        """Test getting user reading history when empty."""
        # Setup
        mock_query = MagicMock()
        mock_filter = MagicMock()
        mock_order = MagicMock()
        mock_limit = MagicMock()

        mock_limit.all.return_value = []
        mock_order.limit.return_value = mock_limit
        mock_filter.order_by.return_value = mock_order
        mock_query.filter_by.return_value = mock_filter
        self.mock_session.query.return_value = mock_query

        # Execute
        readings = get_user_history(self.mock_session, self.mock_user, limit=3)

        # Assert
        self.assertEqual(readings, [])
        mock_query.filter_by.assert_called_once()

    def test_check_daily_reading_first_time(self):
        """Test checking daily reading for first-time user."""
        # Setup
        mock_query = MagicMock()
        mock_filter = MagicMock()

        mock_filter.first.return_value = None
        mock_query.filter_by.return_value = mock_filter
        self.mock_session.query.return_value = mock_query

        # Execute
        can_read, last_reading = check_daily_reading(self.mock_session, self.mock_user)

        # Assert
        self.assertTrue(can_read)
        self.assertIsNone(last_reading)
        mock_query.filter_by.assert_called_once()

    def test_check_daily_reading_recent(self):
        """Test checking daily reading when recent."""
        # Setup
        mock_query = MagicMock()
        mock_filter = MagicMock()
        mock_daily = MagicMock()

        mock_daily.last_reading = datetime.now(timezone.utc) - timedelta(hours=12)
        mock_filter.first.return_value = mock_daily
        mock_query.filter_by.return_value = mock_filter
        self.mock_session.query.return_value = mock_query

        # Execute
        can_read, last_reading = check_daily_reading(self.mock_session, self.mock_user)

        # Assert
        self.assertFalse(can_read)
        self.assertEqual(last_reading, mock_daily.last_reading)
        mock_query.filter_by.assert_called_once()

    def test_check_daily_reading_old(self):
        """Test checking daily reading when old."""
        # Setup
        mock_query = MagicMock()
        mock_filter = MagicMock()
        mock_daily = MagicMock()

        mock_daily.last_reading = datetime.now(timezone.utc) - timedelta(hours=25)
        mock_filter.first.return_value = mock_daily
        mock_query.filter_by.return_value = mock_filter
        self.mock_session.query.return_value = mock_query

        # Execute
        can_read, last_reading = check_daily_reading(self.mock_session, self.mock_user)

        # Assert
        self.assertTrue(can_read)
        self.assertEqual(last_reading, mock_daily.last_reading)
        mock_query.filter_by.assert_called_once()

    def test_update_daily_reading_existing(self):
        """Test updating existing daily reading."""
        # Setup
        mock_query = MagicMock()
        mock_filter = MagicMock()
        mock_daily = MagicMock()

        mock_filter.first.return_value = mock_daily
        mock_query.filter_by.return_value = mock_filter
        self.mock_session.query.return_value = mock_query

        # Execute
        update_daily_reading(self.mock_session, self.mock_user)

        # Assert
        self.assertIsNotNone(mock_daily.last_reading)
        self.mock_session.commit.assert_called_once()

    def test_update_daily_reading_new(self):
        """Test creating new daily reading."""
        # Setup
        mock_query = MagicMock()
        mock_filter = MagicMock()

        mock_filter.first.return_value = None
        mock_query.filter_by.return_value = mock_filter
        self.mock_session.query.return_value = mock_query

        # Execute
        update_daily_reading(self.mock_session, self.mock_user)

        # Assert
        self.mock_session.add.assert_called_once()
        self.mock_session.commit.assert_called_once()

    def test_format_reading_time_until_next(self):
        """Test formatting time until next reading."""
        # Setup
        now = datetime.now(timezone.utc)
        last_reading = now - timedelta(hours=12)

        # Execute
        time_str = format_reading_time_until_next(last_reading)

        # Assert
        hours = int(time_str.split('h')[0])
        self.assertTrue(11 <= hours <= 13, f"Expected around 12 hours, got {time_str}")

if __name__ == '__main__':
    unittest.main()
