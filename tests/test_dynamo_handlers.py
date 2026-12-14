import unittest
from unittest.mock import Mock, patch, MagicMock
import pytest
from telegram.error import BadRequest

from dynamo_handlers import safe_edit_message_text

class TestDynamoHandlers(unittest.TestCase):
    """Tests for dynamo_handlers.py functions."""
    
    def test_safe_edit_message_text_no_change(self):
        """Test that safe_edit_message_text doesn't update when text is unchanged."""
        # Create mock objects
        query = Mock()
        query.message = Mock()
        query.message.text = "Test message"
        query.message.chat_id = 123
        query.message.message_id = 456
        
        context = Mock()
        context.bot = Mock()
        context.bot.edit_message_text = Mock()
        
        # Call the function with the same text
        result = safe_edit_message_text(query, context, "Test message")
        
        # Verify that edit_message_text was not called
        context.bot.edit_message_text.assert_not_called()
        
        # Verify that the function returned False
        self.assertFalse(result)
    
    def test_safe_edit_message_text_with_change(self):
        """Test that safe_edit_message_text updates when text is changed."""
        # Create mock objects
        query = Mock()
        query.message = Mock()
        query.message.text = "Old message"
        query.message.chat_id = 123
        query.message.message_id = 456
        
        context = Mock()
        context.bot = Mock()
        context.bot.edit_message_text = Mock()
        
        # Call the function with different text
        result = safe_edit_message_text(query, context, "New message")
        
        # Verify that edit_message_text was called with the right parameters
        context.bot.edit_message_text.assert_called_once_with(
            text="New message",
            chat_id=123,
            message_id=456,
            parse_mode=None,
            reply_markup=None
        )
        
        # Verify that the function returned True
        self.assertTrue(result)
    
    def test_safe_edit_message_text_with_not_modified_error(self):
        """Test handling of 'Message is not modified' error."""
        # Create mock objects
        query = Mock()
        query.message = Mock()
        query.message.text = "Old message"
        query.message.chat_id = 123
        query.message.message_id = 456
        
        context = Mock()
        context.bot = Mock()
        context.bot.edit_message_text = Mock(
            side_effect=BadRequest("Message is not modified")
        )
        
        # Call the function
        result = safe_edit_message_text(query, context, "New message")
        
        # Verify that edit_message_text was called
        context.bot.edit_message_text.assert_called_once()
        
        # Verify that the function returned False
        self.assertFalse(result)
    
    def test_safe_edit_message_text_with_other_error(self):
        """Test that other BadRequest errors are re-raised."""
        # Create mock objects
        query = Mock()
        query.message = Mock()
        query.message.text = "Old message"
        query.message.chat_id = 123
        query.message.message_id = 456
        
        context = Mock()
        context.bot = Mock()
        context.bot.edit_message_text = Mock(
            side_effect=BadRequest("Some other error")
        )
        
        # Call the function and expect an exception
        with self.assertRaises(BadRequest):
            safe_edit_message_text(query, context, "New message")
        
        # Verify that edit_message_text was called
        context.bot.edit_message_text.assert_called_once()
    
    def test_safe_edit_message_text_with_unexpected_error(self):
        """Test that unexpected errors are re-raised."""
        # Create mock objects
        query = Mock()
        query.message = Mock()
        query.message.text = "Old message"
        query.message.chat_id = 123
        query.message.message_id = 456
        
        context = Mock()
        context.bot = Mock()
        context.bot.edit_message_text = Mock(
            side_effect=ValueError("Unexpected error")
        )
        
        # Call the function and expect an exception
        with self.assertRaises(ValueError):
            safe_edit_message_text(query, context, "New message")
        
        # Verify that edit_message_text was called
        context.bot.edit_message_text.assert_called_once()

if __name__ == '__main__':
    unittest.main()