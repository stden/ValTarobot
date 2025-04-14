import unittest
from unittest.mock import patch, MagicMock
import os
import uuid
from datetime import datetime, timedelta, timezone

# Set up environment variables for testing
os.environ['AWS_ACCESS_KEY_ID'] = 'testing'
os.environ['AWS_SECRET_ACCESS_KEY'] = 'testing'
os.environ['AWS_DEFAULT_REGION'] = 'us-east-1'

# Import the models to test
from dynamo_models import (
    CardModel, UserModel, ReadingModel, BotTextModel,
    ButtonModel, OpenAIPromptModel, UserMessageModel, PaymentModel
)

class TestDynamoModelsBasic(unittest.TestCase):
    """Basic tests for DynamoDB models that don't require external dependencies."""

    def setUp(self):
        """Set up test environment."""
        # Create mock objects for PynamoDB
        self.mock_card = MagicMock(spec=CardModel)
        self.mock_card.id = 1
        self.mock_card.name = "The Fool"
        self.mock_card.description = "New beginnings"
        self.mock_card.upright_meaning = "New beginnings, innocence"
        self.mock_card.reversed_meaning = "Recklessness, risk-taking"
        self.mock_card.image_url = "https://example.com/fool.jpg"

        self.mock_user = MagicMock(spec=UserModel)
        self.mock_user.telegram_id = 12345
        self.mock_user.username = "test_user"
        self.mock_user.first_name = "Test"
        self.mock_user.last_name = "User"

        self.mock_bot_text = MagicMock(spec=BotTextModel)
        self.mock_bot_text.key = "test_key"
        self.mock_bot_text.text = "Test text with {placeholder}"
        self.mock_bot_text.description = "Test description"

    @patch('dynamo_models.CardModel.get')
    def test_get_card_by_id(self, mock_get):
        """Test getting a card by ID."""
        # Setup
        mock_get.return_value = self.mock_card

        # Execute
        card = CardModel.get_card_by_id(1)

        # Assert
        self.assertEqual(card, self.mock_card)
        mock_get.assert_called_once_with(1)

    @patch('dynamo_models.CardModel.get')
    def test_get_card_by_id_not_found(self, mock_get):
        """Test getting a card that doesn't exist."""
        # Setup
        mock_get.side_effect = CardModel.DoesNotExist()

        # Execute
        card = CardModel.get_card_by_id(999)

        # Assert
        self.assertIsNone(card)
        mock_get.assert_called_once_with(999)

    @patch('dynamo_models.UserModel.get')
    def test_get_or_create_user_existing(self, mock_get):
        """Test getting an existing user."""
        # Setup
        mock_get.return_value = self.mock_user

        # Execute
        user = UserModel.get_or_create(12345)

        # Assert
        self.assertEqual(user, self.mock_user)
        mock_get.assert_called_once_with(12345)

    @patch('dynamo_models.UserModel.get')
    @patch('dynamo_models.UserModel.save')
    def test_get_or_create_user_new(self, mock_save, mock_get):
        """Test creating a new user."""
        # Setup
        mock_get.side_effect = UserModel.DoesNotExist()

        # Execute
        user = UserModel.get_or_create(67890, username="new_user", first_name="New", last_name="User")

        # Assert
        self.assertIsNotNone(user)
        self.assertEqual(user.telegram_id, 67890)
        self.assertEqual(user.username, "new_user")
        mock_get.assert_called_once_with(67890)
        mock_save.assert_called_once()

    @patch('dynamo_models.BotTextModel.get')
    def test_get_text(self, mock_get):
        """Test getting a text by key."""
        # Setup
        mock_get.return_value = self.mock_bot_text

        # Execute
        text = BotTextModel.get_text("test_key", placeholder="value")

        # Assert
        self.assertEqual(text, "Test text with value")
        mock_get.assert_called_once_with("test_key")

    @patch('dynamo_models.BotTextModel.get')
    def test_get_text_not_found(self, mock_get):
        """Test getting a text that doesn't exist."""
        # Setup
        mock_get.side_effect = BotTextModel.DoesNotExist()

        # Execute
        text = BotTextModel.get_text("missing_key")

        # Assert
        self.assertEqual(text, "Missing text: missing_key")
        mock_get.assert_called_once_with("missing_key")

    def test_get_text_format_error(self):
        """Test getting a text with formatting error."""
        # Instead of trying to mock the string.format method to raise KeyError,
        # we'll test the error handling directly by calling the method with
        # a known format string and wrong arguments

        # Create a real BotTextModel instance with a format string
        with patch.object(BotTextModel, 'get', return_value=MagicMock(text="Hello {name}!")):
            # Execute with wrong parameter (wrong_name instead of name)
            text = BotTextModel.get_text("greeting", wrong_name="Test")

            # Assert that the error message contains the key
            self.assertEqual(text, "Format error in text: greeting")

    @patch('dynamo_models.UserMessageModel.save')
    def test_save_user_message(self, mock_save):
        """Test saving a user message."""
        # Execute
        message = UserMessageModel.save_user_message(
            telegram_id=12345,
            chat_id=12345,
            message_text="Hello, bot!",
            message_type="text"
        )

        # Assert
        self.assertIsNotNone(message)
        self.assertEqual(message.telegram_id, 12345)
        self.assertEqual(message.message_text, "Hello, bot!")
        self.assertFalse(message.is_bot_message)
        mock_save.assert_called_once()

    @patch('dynamo_models.UserMessageModel.save')
    def test_save_bot_message(self, mock_save):
        """Test saving a bot message."""
        # Execute
        message = UserMessageModel.save_bot_message(
            telegram_id=12345,
            chat_id=12345,
            message_text="Hello, user!",
            message_type="text"
        )

        # Assert
        self.assertIsNotNone(message)
        self.assertEqual(message.telegram_id, 12345)
        self.assertEqual(message.message_text, "Hello, user!")
        self.assertTrue(message.is_bot_message)
        mock_save.assert_called_once()

if __name__ == '__main__':
    unittest.main()
