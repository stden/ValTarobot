"""
Integration test for the daily_command handler.
"""
import pytest
from unittest.mock import patch, MagicMock, AsyncMock
from telegram import Update, User, Chat, Message

from dynamo_handlers import daily_command

@pytest.fixture
def mock_update():
    """Create a mock Update object for testing."""
    update = MagicMock(spec=Update)
    update.effective_user = MagicMock(spec=User)
    update.effective_user.id = 123456789
    update.effective_user.username = "test_user"
    update.effective_user.first_name = "Test"
    update.effective_user.last_name = "User"
    
    update.effective_chat = MagicMock(spec=Chat)
    update.effective_chat.id = 987654321
    
    update.message = MagicMock(spec=Message)
    update.message.text = "/daily"
    update.message.reply_text = AsyncMock()
    
    return update

@pytest.fixture
def mock_context():
    """Create a mock Context object for testing."""
    context = MagicMock()
    context.bot = MagicMock()
    context.bot.send_message = AsyncMock()
    return context

@pytest.mark.asyncio
async def test_daily_command_success(mock_update, mock_context):
    """Test the daily_command handler when a card is available."""
    # Mock the message_service.save_user_message function
    with patch('services.message_service.save_user_message') as mock_save_message:
        # Mock the card_service.check_daily_card_availability function
        with patch('services.card_service.check_daily_card_availability') as mock_check:
            # Set up the mock to return that a card is available
            mock_check.return_value = (True, None)
            
            # Mock the card_service.get_daily_card function
            with patch('services.card_service.get_daily_card') as mock_get_card:
                # Set up the mock to return a sample card
                sample_card = {
                    'card': {
                        'id': 1,
                        'name': 'The Fool',
                        'description': 'The Fool represents new beginnings.',
                        'upright_meaning': 'Beginnings, innocence, spontaneity.',
                        'reversed_meaning': 'Holding back, recklessness, risk-taking.'
                    },
                    'is_reversed': False
                }
                mock_get_card.return_value = sample_card
                
                # Mock the storage_service.get_text function
                with patch('services.storage_service.get_text') as mock_get_text:
                    # Set up the mock to return sample texts
                    def mock_get_text_side_effect(key, **kwargs):
                        if key == "openai_thinking":
                            return "Thinking..."
                        elif key == "upright":
                            return "upright"
                        elif key == "openai_daily_enhanced":
                            return "Your card for today is: "
                        return f"Text for {key}"
                    
                    mock_get_text.side_effect = mock_get_text_side_effect
                    
                    # Mock the openai_service.enhance_card_meaning function
                    with patch('services.openai_service.enhance_card_meaning') as mock_enhance:
                        # Set up the mock to return an enhanced meaning
                        mock_enhance.return_value = "Enhanced meaning for The Fool."
                        
                        # Call the handler
                        await daily_command(mock_update, mock_context)
                        
                        # Check that the mocks were called with the correct arguments
                        mock_save_message.assert_called_once_with(
                            telegram_id=123456789,
                            chat_id=987654321,
                            message_text="/daily",
                            message_type="command"
                        )
                        
                        mock_check.assert_called_once_with(123456789)
                        mock_get_card.assert_called_once_with(123456789)
                        mock_enhance.assert_called_once_with(
                            "The Fool",
                            False,
                            "Beginnings, innocence, spontaneity."
                        )
                        
                        # Check that the message was sent with the correct text
                        mock_update.message.reply_text.assert_called()
                        call_args = mock_update.message.reply_text.call_args[0]
                        assert "The Fool" in call_args[0]
                        assert "Enhanced meaning" in call_args[0]

@pytest.mark.asyncio
async def test_daily_command_unavailable(mock_update, mock_context):
    """Test the daily_command handler when a card is unavailable."""
    # Mock the message_service.save_user_message function
    with patch('services.message_service.save_user_message') as mock_save_message:
        # Mock the card_service.check_daily_card_availability function
        with patch('services.card_service.check_daily_card_availability') as mock_check:
            # Set up the mock to return that a card is unavailable
            mock_check.return_value = (False, "12h 34m")
            
            # Mock the storage_service.get_text function
            with patch('services.storage_service.get_text') as mock_get_text:
                # Set up the mock to return a message about unavailability
                mock_get_text.return_value = "Card unavailable. Try again in {time_until}."
                
                # Call the handler
                await daily_command(mock_update, mock_context)
                
                # Check that the mocks were called with the correct arguments
                mock_save_message.assert_called_once_with(
                    telegram_id=123456789,
                    chat_id=987654321,
                    message_text="/daily",
                    message_type="command"
                )
                
                mock_check.assert_called_once_with(123456789)
                mock_get_text.assert_called_once_with("daily_unavailable", time_until="12h 34m")
                
                # Check that the message was sent with the correct text
                mock_update.message.reply_text.assert_called_once()
                call_args = mock_update.message.reply_text.call_args[0]
                assert "Card unavailable" in call_args[0]

@pytest.mark.asyncio
async def test_daily_command_error(mock_update, mock_context):
    """Test the daily_command handler when an error occurs with OpenAI."""
    # Mock the message_service.save_user_message function
    with patch('services.message_service.save_user_message') as mock_save_message:
        # Mock the card_service.check_daily_card_availability function
        with patch('services.card_service.check_daily_card_availability') as mock_check:
            # Set up the mock to return that a card is available
            mock_check.return_value = (True, None)
            
            # Mock the card_service.get_daily_card function
            with patch('services.card_service.get_daily_card') as mock_get_card:
                # Set up the mock to return a sample card
                sample_card = {
                    'card': {
                        'id': 1,
                        'name': 'The Fool',
                        'description': 'The Fool represents new beginnings.',
                        'upright_meaning': 'Beginnings, innocence, spontaneity.',
                        'reversed_meaning': 'Holding back, recklessness, risk-taking.'
                    },
                    'is_reversed': False
                }
                mock_get_card.return_value = sample_card
                
                # Mock the storage_service.get_text function
                with patch('services.storage_service.get_text') as mock_get_text:
                    # Set up the mock to return sample texts
                    def mock_get_text_side_effect(key, **kwargs):
                        if key == "openai_thinking":
                            return "Thinking..."
                        elif key == "upright":
                            return "upright"
                        elif key == "card_full_format":
                            return "{name} ({orientation}): {description}\n\n{meaning}"
                        elif key == "daily_card_header":
                            return "Your card for today: "
                        return f"Text for {key}"
                    
                    mock_get_text.side_effect = mock_get_text_side_effect
                    
                    # Mock the openai_service.enhance_card_meaning function to raise an exception
                    with patch('services.openai_service.enhance_card_meaning') as mock_enhance:
                        mock_enhance.side_effect = Exception("OpenAI API error")
                        
                        # Call the handler
                        await daily_command(mock_update, mock_context)
                        
                        # Check that the mocks were called with the correct arguments
                        mock_save_message.assert_called_once_with(
                            telegram_id=123456789,
                            chat_id=987654321,
                            message_text="/daily",
                            message_type="command"
                        )
                        
                        mock_check.assert_called_once_with(123456789)
                        mock_get_card.assert_called_once_with(123456789)
                        mock_enhance.assert_called_once_with(
                            "The Fool",
                            False,
                            "Beginnings, innocence, spontaneity."
                        )
                        
                        # Check that the message was sent with the correct text
                        mock_update.message.reply_text.assert_called()
                        call_args = mock_update.message.reply_text.call_args[0]
                        assert "The Fool" in call_args[0]
                        assert "Your card for today" in call_args[0]