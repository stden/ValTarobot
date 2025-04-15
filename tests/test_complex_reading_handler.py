"""
Тесты для модуля обработки комплексных раскладов Таро (complex_reading_handler.py).
"""
import unittest
from unittest.mock import patch, MagicMock, AsyncMock

from telegram import Update, User, Chat, Message, CallbackQuery
from telegram.ext import ContextTypes, CallbackContext

import complex_reading_handler


class TestComplexReadingHandler(unittest.TestCase):
    """Тесты для модуля обработки комплексных раскладов Таро."""

    def setUp(self):
        """Подготовка тестов."""
        # Создаем мок-объекты для Update и Context
        self.update = MagicMock(spec=Update)
        self.context = MagicMock(spec=ContextTypes.DEFAULT_TYPE)
        
        # Настраиваем дополнительные атрибуты update
        self.user = MagicMock(spec=User)
        self.user.id = 12345
        self.user.username = "test_user"
        self.user.first_name = "Test"
        
        self.chat = MagicMock(spec=Chat)
        self.chat.id = 12345
        
        self.message = MagicMock(spec=Message)
        self.message.message_id = 1
        self.message.chat = self.chat
        self.message.from_user = self.user
        
        self.update.message = self.message
        self.update.effective_chat = self.chat
        self.update.effective_user = self.user
        
        # Настраиваем контекст
        self.context.user_data = {}
        self.context.bot = MagicMock()
        self.context.bot.send_message = AsyncMock()
        self.context.bot.edit_message_text = AsyncMock()
        self.context.bot.send_photo = AsyncMock()
    
    def test_format_questions_and_cards(self):
        """Тест форматирования вопросов и карт для промпта."""
        questions = ["Что меня ждет в ближайшем будущем?", "Какие препятствия могут возникнуть?"]
        cards = [
            {"name": "Шут", "is_reversed": False, "position": "Вопрос 1"},
            {"name": "Маг", "is_reversed": True, "position": "Вопрос 2"}
        ]
        
        result = complex_reading_handler.format_questions_and_cards(questions, cards)
        
        # Проверяем, что результат содержит все необходимые данные
        self.assertIn("Вопрос 1: Что меня ждет в ближайшем будущем?", result)
        self.assertIn("Карта: Шут (прямое положение)", result)
        self.assertIn("Вопрос 2: Какие препятствия могут возникнуть?", result)
        self.assertIn("Карта: Маг (перевернутое положение)", result)
    
    @patch('complex_reading_handler.dynamo_bot_texts.get_text')
    @patch('complex_reading_handler.register_user')
    async def test_start_complex_reading(self, mock_register_user, mock_get_text):
        """Тест начала комплексного расклада."""
        # Настраиваем моки
        mock_register_user.return_value = True
        mock_get_text.return_value = "Опишите вашу ситуацию или вопрос"
        
        # Вызываем функцию начала комплексного расклада
        result = await complex_reading_handler.start_complex_reading(self.update, self.context)
        
        # Проверяем результат
        self.assertEqual(result, complex_reading_handler.SITUATION_DESCRIPTION)
        mock_register_user.assert_called_once()
        mock_get_text.assert_called_once()
        self.context.bot.send_message.assert_called_once()
        
        # Проверяем, что запрос на описание ситуации отправлен пользователю
        call_args = self.context.bot.send_message.call_args[1]
        self.assertEqual(call_args['chat_id'], 12345)
        self.assertEqual(call_args['text'], "Опишите вашу ситуацию или вопрос")
    
    @patch('complex_reading_handler.dynamo_bot_texts.get_text')
    @patch('complex_reading_handler.openai')
    @patch('complex_reading_handler.get_openai_prompt')
    async def test_process_situation(self, mock_get_prompt, mock_openai, mock_get_text):
        """Тест обработки описания ситуации."""
        # Настраиваем сообщение с описанием ситуации
        self.message.text = "Хочу понять, как будет развиваться моя карьера в ближайшие месяцы"
        
        # Настраиваем моки для OpenAI
        mock_get_prompt.return_value = "Промпт для генерации вопросов"
        mock_completion = MagicMock()
        mock_completion.choices[0].message.content = '["Как будет развиваться моя карьера?", "Какие препятствия могут возникнуть?", "Как мне преодолеть эти препятствия?"]'
        mock_openai.chat.completions.create.return_value = mock_completion
        
        # Настраиваем моки для текстов
        mock_get_text.return_value = "Сгенерированы вопросы для комплексного расклада"
        
        # Вызываем функцию обработки ситуации
        result = await complex_reading_handler.process_situation(self.update, self.context)
        
        # Проверяем результат
        self.assertEqual(result, complex_reading_handler.QUESTION_CONFIRMATION)
        
        # Проверяем, что OpenAI был вызван для генерации вопросов
        mock_openai.chat.completions.create.assert_called_once()
        
        # Проверяем, что сгенерированные вопросы сохранены в контексте
        self.assertEqual(len(self.context.user_data.get('questions', [])), 3)
        
        # Проверяем, что сообщение с вопросами было отправлено пользователю
        self.context.bot.send_message.assert_called_once()
    
    @patch('complex_reading_handler.dynamo_bot_texts.get_text')
    async def test_button_handler_confirm(self, mock_get_text):
        """Тест обработки подтверждения вопросов."""
        # Настраиваем Update для имитации колбэка
        callback_query = MagicMock(spec=CallbackQuery)
        callback_query.data = "confirm"
        callback_query.message = self.message
        self.update.callback_query = callback_query
        
        # Настраиваем контекст с вопросами
        self.context.user_data = {
            'questions': ["Вопрос 1", "Вопрос 2", "Вопрос 3"],
            'situation': "Моя ситуация"
        }
        
        # Настраиваем моки
        mock_get_text.return_value = "Отличные вопросы! Теперь я сделаю расклад."
        
        # Вызываем обработчик кнопки
        result = await complex_reading_handler.button_handler(self.update, self.context)
        
        # Проверяем результат
        self.assertEqual(result, complex_reading_handler.DOING_READING)
        
        # Проверяем, что был отправлен ответ на колбэк
        callback_query.answer.assert_called_once()
        
        # Проверяем, что было отправлено сообщение о начале расклада
        self.context.bot.send_message.assert_called_once()

    @patch('complex_reading_handler.dynamo_bot_texts.get_text')
    async def test_button_handler_refine(self, mock_get_text):
        """Тест обработки уточнения вопросов."""
        # Настраиваем Update для имитации колбэка
        callback_query = MagicMock(spec=CallbackQuery)
        callback_query.data = "refine"
        callback_query.message = self.message
        self.update.callback_query = callback_query
        
        # Настраиваем контекст с вопросами
        self.context.user_data = {
            'questions': ["Вопрос 1", "Вопрос 2", "Вопрос 3"],
            'situation': "Моя ситуация"
        }
        
        # Настраиваем моки
        mock_get_text.return_value = "Какие вопросы вы хотели бы изменить?"
        
        # Вызываем обработчик кнопки
        result = await complex_reading_handler.button_handler(self.update, self.context)
        
        # Проверяем результат
        self.assertEqual(result, complex_reading_handler.QUESTION_REFINEMENT)
        
        # Проверяем, что был отправлен ответ на колбэк
        callback_query.answer.assert_called_once()
        
        # Проверяем, что было отправлено сообщение с запросом уточнений
        self.context.bot.send_message.assert_called_once()

    @patch('complex_reading_handler.dynamo_bot_texts.get_text')
    async def test_cancel(self, mock_get_text):
        """Тест отмены расклада."""
        # Настраиваем моки
        mock_get_text.return_value = "Расклад отменен"
        
        # Вызываем функцию отмены
        result = await complex_reading_handler.cancel(self.update, self.context)
        
        # Проверяем результат
        self.assertEqual(result, complex_reading_handler.ConversationHandler.END)
        mock_get_text.assert_called_once()
        self.context.bot.send_message.assert_called_once()
        
        # Проверяем, что данные пользователя очищены
        self.assertEqual(self.context.user_data, {})


if __name__ == '__main__':
    unittest.main()