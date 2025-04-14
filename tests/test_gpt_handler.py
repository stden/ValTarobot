"""
Тесты для модуля обработки запросов к OpenAI (gpt_handler.py).
"""
import os
import unittest
from unittest.mock import patch, MagicMock

import gpt_handler


class TestGptHandler(unittest.TestCase):
    """Тесты для модуля обработки запросов к OpenAI."""

    def setUp(self):
        """Set up test environment."""
        # Ensure the OPENAI_API_KEY environment variable is set for testing
        if "OPENAI_API_KEY" not in os.environ:
            os.environ["OPENAI_API_KEY"] = "test_api_key"

    @patch('gpt_handler.OpenAIPromptModel.get_prompt')
    def test_get_prompt_from_db_success(self, mock_get_prompt):
        """Test successful retrieval of a prompt from the database."""
        # Set up the mock to return a sample prompt
        mock_prompt = {
            "id": "test_prompt",
            "system_prompt": "You are a test assistant",
            "user_prompt_template": "This is a test prompt: {test_param}",
            "max_tokens": 100,
            "temperature": 0.7
        }
        mock_get_prompt.return_value = mock_prompt

        # Call the function
        result = gpt_handler.get_prompt_from_db("test_prompt")

        # Verify the result
        self.assertEqual(result, mock_prompt)
        mock_get_prompt.assert_called_once_with("test_prompt")

    @patch('gpt_handler.OpenAIPromptModel.get_prompt')
    def test_get_prompt_from_db_error(self, mock_get_prompt):
        """Test error handling when retrieving a prompt fails."""
        # Set up the mock to raise an exception
        mock_get_prompt.side_effect = Exception("Database error")

        # Call the function
        result = gpt_handler.get_prompt_from_db("test_prompt")

        # Verify the result is None
        self.assertIsNone(result)
        mock_get_prompt.assert_called_once_with("test_prompt")

    @patch('gpt_handler.get_prompt_from_db')
    @patch('gpt_handler.openai.chat.completions.create')
    def test_generate_response_with_db_prompt(self, mock_create, mock_get_prompt):
        """Test generating a response using a prompt from the database."""
        # Set up the mock to return a sample prompt
        mock_prompt = {
            "id": "test_prompt",
            "system_prompt": "You are a test assistant",
            "user_prompt_template": "This is a test prompt: {test_param}",
            "max_tokens": 100,
            "temperature": 0.7
        }
        mock_get_prompt.return_value = mock_prompt

        # Set up the mock for OpenAI API response
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = "This is a test response"
        mock_create.return_value = mock_response

        # Call the function with a parameter for the prompt template
        result = gpt_handler.generate_response("Test prompt", prompt_id="test_prompt", test_param="value")

        # Verify the result
        self.assertEqual(result, "This is a test response")
        mock_get_prompt.assert_called_once_with("test_prompt")
        mock_create.assert_called_once()

        # Verify that the correct messages were passed to the API
        call_args = mock_create.call_args[1]
        self.assertEqual(call_args["model"], "gpt-4o")
        self.assertEqual(call_args["max_tokens"], 100)
        self.assertEqual(call_args["temperature"], 0.7)

        # Check that the messages include the system prompt and formatted user prompt
        messages = call_args["messages"]
        self.assertEqual(messages[0]["role"], "system")
        self.assertEqual(messages[0]["content"], "You are a test assistant")
        self.assertEqual(messages[1]["role"], "user")
        self.assertEqual(messages[1]["content"], "This is a test prompt: value")

    @patch('gpt_handler.get_prompt_from_db')
    @patch('gpt_handler.openai.chat.completions.create')
    def test_generate_response_without_db_prompt(self, mock_create, mock_get_prompt):
        """Test generating a response when the prompt is not found in the database."""
        # Set up the mock to return None (prompt not found)
        mock_get_prompt.return_value = None

        # Set up the mock for OpenAI API response
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = "This is a test response"
        mock_create.return_value = mock_response

        # Call the function
        result = gpt_handler.generate_response("Test prompt", prompt_id="nonexistent_prompt")

        # Verify the result
        self.assertEqual(result, "This is a test response")
        mock_get_prompt.assert_called_once_with("nonexistent_prompt")
        mock_create.assert_called_once()

        # Verify that default values were used
        call_args = mock_create.call_args[1]
        self.assertEqual(call_args["model"], "gpt-4o")
        self.assertEqual(call_args["max_tokens"], 500)
        self.assertEqual(call_args["temperature"], 0.7)

    @patch('gpt_handler.get_prompt_from_db')
    @patch('gpt_handler.generate_response')
    def test_enhance_card_meaning(self, mock_generate_response, mock_get_prompt):
        """Test enhancing a card meaning."""
        # Set up the mock to return a sample prompt
        mock_prompt = {
            "id": "enhance_card_meaning",
            "system_prompt": "You are a tarot expert",
            "user_prompt_template": "Card: {card_name} in {position} position. Meaning: {original_meaning}",
            "max_tokens": 200,
            "temperature": 0.7
        }
        mock_get_prompt.return_value = mock_prompt

        # Set up the mock for generate_response
        mock_generate_response.return_value = "Enhanced card meaning"

        # Call the function
        result = gpt_handler.enhance_card_meaning("The Fool", False, "New beginnings")

        # Verify the result
        self.assertEqual(result, "Enhanced card meaning")
        mock_get_prompt.assert_called_once_with("enhance_card_meaning")
        mock_generate_response.assert_called_once()

        # Verify that the correct parameters were passed to generate_response
        call_args = mock_generate_response.call_args
        self.assertEqual(call_args[1]["prompt_id"], "enhance_card_meaning")
        self.assertEqual(call_args[1]["card_name"], "The Fool")
        self.assertEqual(call_args[1]["position"], "прямом")
        self.assertEqual(call_args[1]["original_meaning"], "New beginnings")

    @patch('gpt_handler.get_prompt_from_db')
    @patch('gpt_handler.generate_response')
    def test_interpret_daily_card(self, mock_generate_response, mock_get_prompt):
        """Test interpreting a daily card."""
        # Set up the mock to return a sample prompt
        mock_prompt = {
            "id": "daily_card_interpretation",
            "system_prompt": "You are a tarot expert",
            "user_prompt_template": "Daily card: {card_name} in {position} position. Meaning: {original_meaning}",
            "max_tokens": 300,
            "temperature": 0.7
        }
        mock_get_prompt.return_value = mock_prompt

        # Set up the mock for generate_response
        mock_generate_response.return_value = "Daily card interpretation"

        # Call the function
        result = gpt_handler.interpret_daily_card("The Empress", True, "Abundance reversed")

        # Verify the result
        self.assertEqual(result, "Daily card interpretation")
        mock_get_prompt.assert_called_once_with("daily_card_interpretation")
        mock_generate_response.assert_called_once()

        # Verify that the correct parameters were passed to generate_response
        call_args = mock_generate_response.call_args
        self.assertEqual(call_args[1]["prompt_id"], "daily_card_interpretation")
        self.assertEqual(call_args[1]["card_name"], "The Empress")
        self.assertEqual(call_args[1]["position"], "перевернутом")
        self.assertEqual(call_args[1]["original_meaning"], "Abundance reversed")

    @patch('gpt_handler.get_prompt_from_db')
    @patch('gpt_handler.generate_response')
    def test_interpret_tarot_reading(self, mock_generate_response, mock_get_prompt):
        """Test interpreting a tarot reading."""
        # Set up the mock to return a sample prompt
        mock_prompt = {
            "id": "interpret_reading",
            "system_prompt": "You are a tarot expert",
            "user_prompt_template": "{cards_context}\n{question_context}Interpret this reading.",
            "max_tokens": 500,
            "temperature": 0.7
        }
        mock_get_prompt.return_value = mock_prompt

        # Set up the mock for generate_response
        mock_generate_response.return_value = "Tarot reading interpretation"

        # Create sample cards info
        cards_info = [
            {"name": "The Fool", "position": "past", "reversed": False},
            {"name": "The Magician", "position": "present", "reversed": True},
            {"name": "The High Priestess", "position": "future", "reversed": False}
        ]

        # Call the function with a question
        result = gpt_handler.interpret_tarot_reading(cards_info, question="Will I find love?")

        # Verify the result
        self.assertEqual(result, "Tarot reading interpretation")
        mock_get_prompt.assert_called_once_with("interpret_reading")
        mock_generate_response.assert_called_once()

        # Verify that the correct parameters were passed to generate_response
        call_args = mock_generate_response.call_args
        self.assertEqual(call_args[1]["prompt_id"], "interpret_reading")

        # The prompt should contain information about all cards
        prompt = call_args[0][0]
        self.assertIn("Карта 1: The Fool - past - прямая", prompt)
        self.assertIn("Карта 2: The Magician - present - перевернута", prompt)
        self.assertIn("Карта 3: The High Priestess - future - прямая", prompt)
        self.assertIn("Вопрос пользователя: Will I find love?", prompt)

    @patch('gpt_handler.openai.chat.completions.create')
    def test_get_tarot_reading(self, mock_create):
        """Test the asynchronous get_tarot_reading function."""
        # Set up the mock for OpenAI API response
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = "Advanced tarot reading"
        mock_create.return_value = mock_response

        # Call the function
        result = gpt_handler.get_tarot_reading("Tell me about my future")

        # Verify the result
        self.assertEqual(result, "Advanced tarot reading")
        mock_create.assert_called_once()

        # Verify that the correct parameters were passed to the API
        call_args = mock_create.call_args[1]
        self.assertEqual(call_args["model"], "gpt-4o")
        self.assertEqual(call_args["max_tokens"], 2000)
        self.assertEqual(call_args["temperature"], 0.7)

        # Check that the messages include the prompt
        messages = call_args["messages"]
        self.assertEqual(messages[1]["role"], "user")
        self.assertEqual(messages[1]["content"], "Tell me about my future")


if __name__ == '__main__':
    unittest.main()
