"""
Тесты для модуля complex_reading_handler, отвечающего за комплексный расклад Таро.
"""
import unittest
from unittest.mock import patch, MagicMock, AsyncMock
import json
import os
import pytest

from telegram import Update, CallbackQuery, Message, Chat, User, InlineKeyboardMarkup
from telegram.ext import ConversationHandler, ContextTypes

from complex_reading_handler import (
    start_complex_reading, process_situation, button_handler,
    process_question_refinement, cancel, format_questions_and_cards,
    DESCRIBE_SITUATION, CONFIRM_QUESTIONS, REFINE_QUESTIONS,
    CHOOSE_CARDS_METHOD, DRAW_CARDS, SHOW_READING
)


class TestComplexReadingHandler(unittest.TestCase):
    """Тесты для функций модуля complex_reading_handler."""
    
    def setUp(self):
        """Подготовка окружения для тестов."""
        # Мокируем объекты Telegram
        self.update = MagicMock(spec=Update)
        self.context = MagicMock(spec=ContextTypes.DEFAULT_TYPE)
        self.context.user_data = {}
        
        # Создаем мок для пользователя
        self.user = MagicMock(spec=User)
        self.user.id = 12345
        self.user.username = "testuser"
        self.user.first_name = "Test"
        self.user.last_name = "User"
        
        # Создаем мок для сообщения
        self.message = MagicMock(spec=Message)
        self.message.reply_text = AsyncMock()
        self.message.delete = AsyncMock()
        
        # Создаем мок для callback_query
        self.callback_query = MagicMock(spec=CallbackQuery)
        self.callback_query.answer = AsyncMock()
        self.callback_query.edit_message_text = AsyncMock()
        self.callback_query.message = self.message
        
        # Подключаем моки к update
        self.update.effective_user = self.user
        self.update.message = self.message
        self.update.callback_query = self.callback_query
        
        # Патчи для внешних зависимостей
        self.user_model_patcher = patch('complex_reading_handler.UserModel')
        self.mock_user_model = self.user_model_patcher.start()
        
        self.card_model_patcher = patch('complex_reading_handler.CardModel')
        self.mock_card_model = self.card_model_patcher.start()
        
        self.reading_model_patcher = patch('complex_reading_handler.ReadingModel')
        self.mock_reading_model = self.reading_model_patcher.start()
        
        self.generate_response_patcher = patch('complex_reading_handler.generate_response')
        self.mock_generate_response = self.generate_response_patcher.start()
        
        self.get_random_card_patcher = patch('complex_reading_handler.get_random_card')
        self.mock_get_random_card = self.get_random_card_patcher.start()
        
        # Настройка mock_user_model для возврата модели пользователя
        mock_user = MagicMock()
        mock_user.can_read_daily.return_value = True
        self.mock_user_model.get_or_create.return_value = mock_user
    
    def tearDown(self):
        """Очистка после тестов."""
        self.user_model_patcher.stop()
        self.card_model_patcher.stop()
        self.reading_model_patcher.stop()
        self.generate_response_patcher.stop()
        self.get_random_card_patcher.stop()
    
    def test_format_questions_and_cards(self):
        """Тест функции форматирования вопросов и карт."""
        questions = ["Вопрос 1", "Вопрос 2"]
        cards = [
            {"name": "Карта 1", "is_reversed": False},
            {"name": "Карта 2", "is_reversed": True}
        ]
        
        result = format_questions_and_cards(questions, cards)
        
        expected = "Вопрос 1: Вопрос 1\nКарта: Карта 1 в прямом положении"
        expected += "\n\n"
        expected += "Вопрос 2: Вопрос 2\nКарта: Карта 2 в перевернутом положении"
        
        self.assertEqual(result, expected)
    
    @pytest.mark.asyncio
    async def test_start_complex_reading(self):
        """Тест начала комплексного расклада."""
        result = await start_complex_reading(self.update, self.context)
        
        # Проверяем вызов метода get_or_create для создания или получения пользователя
        self.mock_user_model.get_or_create.assert_called_once_with(
            telegram_id=self.user.id,
            username=self.user.username,
            first_name=self.user.first_name,
            last_name=self.user.last_name
        )
        
        # Проверяем инициализацию данных для расклада
        self.assertIn('complex_reading', self.context.user_data)
        self.assertEqual(self.context.user_data['complex_reading']['user_id'], self.user.id)
        self.assertEqual(self.context.user_data['complex_reading']['refinement_count'], 0)
        self.assertEqual(self.context.user_data['complex_reading']['questions'], [])
        self.assertEqual(self.context.user_data['complex_reading']['cards'], [])
        
        # Проверяем отправку сообщения пользователю
        self.message.reply_text.assert_called_once()
        
        # Проверяем возвращаемое состояние
        self.assertEqual(result, DESCRIBE_SITUATION)
    
    @pytest.mark.asyncio
    async def test_process_situation(self):
        """Тест обработки описания ситуации."""
        # Настройка мока сообщения
        self.message.text = "Моя тестовая ситуация"
        
        # Настройка мока для генерации вопросов
        self.mock_generate_response.return_value = "1. Вопрос 1\n2. Вопрос 2"
        
        # Инициализируем контекст
        self.context.user_data = {'complex_reading': {'user_id': self.user.id, 'refinement_count': 0, 'questions': [], 'cards': []}}
        
        result = await process_situation(self.update, self.context)
        
        # Проверяем сохранение ситуации в контексте
        self.assertEqual(self.context.user_data['complex_reading']['situation'], "Моя тестовая ситуация")
        
        # Проверяем вызов функции generate_response
        self.mock_generate_response.assert_called_once()
        
        # Проверяем сохранение вопросов в контексте
        self.assertEqual(len(self.context.user_data['complex_reading']['questions']), 2)
        
        # Проверяем отправку сообщения пользователю
        self.message.reply_text.assert_called()
        
        # Проверяем возвращаемое состояние
        self.assertEqual(result, CONFIRM_QUESTIONS)
    
    @pytest.mark.asyncio
    async def test_button_handler_confirm_questions(self):
        """Тест обработки нажатия кнопки подтверждения вопросов."""
        # Настройка callback_query
        self.callback_query.data = "confirm_questions"
        
        # Инициализируем контекст
        self.context.user_data = {'complex_reading': {'user_id': self.user.id, 'questions': ["Вопрос 1", "Вопрос 2"]}}
        
        result = await button_handler(self.update, self.context)
        
        # Проверяем вызов метода answer
        self.callback_query.answer.assert_called_once()
        
        # Проверяем редактирование сообщения
        self.callback_query.edit_message_text.assert_called_once()
        
        # Проверяем возвращаемое состояние
        self.assertEqual(result, CHOOSE_CARDS_METHOD)
    
    @pytest.mark.asyncio
    async def test_button_handler_refine_questions(self):
        """Тест обработки нажатия кнопки уточнения вопросов."""
        # Настройка callback_query
        self.callback_query.data = "refine_questions"
        
        # Инициализируем контекст
        self.context.user_data = {'complex_reading': {'user_id': self.user.id, 'refinement_count': 0, 'questions': ["Вопрос 1", "Вопрос 2"]}}
        
        result = await button_handler(self.update, self.context)
        
        # Проверяем вызов метода answer
        self.callback_query.answer.assert_called_once()
        
        # Проверяем редактирование сообщения
        self.callback_query.edit_message_text.assert_called_once()
        
        # Проверяем возвращаемое состояние
        self.assertEqual(result, REFINE_QUESTIONS)
    
    @pytest.mark.asyncio
    async def test_process_question_refinement(self):
        """Тест обработки уточнений пользователя к вопросам."""
        # Настройка мока сообщения
        self.message.text = "Уточнение к вопросам"
        
        # Настройка мока для генерации уточненных вопросов
        self.mock_generate_response.return_value = "1. Уточненный вопрос 1\n2. Уточненный вопрос 2"
        
        # Инициализируем контекст
        self.context.user_data = {
            'complex_reading': {
                'user_id': self.user.id,
                'refinement_count': 0,
                'questions': ["Вопрос 1", "Вопрос 2"]
            }
        }
        
        result = await process_question_refinement(self.update, self.context)
        
        # Проверяем увеличение счетчика уточнений
        self.assertEqual(self.context.user_data['complex_reading']['refinement_count'], 1)
        
        # Проверяем вызов функции generate_response
        self.mock_generate_response.assert_called_once()
        
        # Проверяем обновление вопросов в контексте
        self.assertIn('questions', self.context.user_data['complex_reading'])
        
        # Проверяем отправку сообщения пользователю
        self.message.reply_text.assert_called()
        
        # Проверяем возвращаемое состояние
        self.assertEqual(result, CONFIRM_QUESTIONS)
    
    @pytest.mark.asyncio
    async def test_button_handler_auto_cards(self):
        """Тест обработки нажатия кнопки автоматического получения карт."""
        # Настройка callback_query
        self.callback_query.data = "auto_cards"
        
        # Настройка мока для получения случайной карты
        card1 = {"id": 1, "name": "Карта 1", "upright_meaning": "Прямое значение 1", "reversed_meaning": "Перевернутое значение 1"}
        card2 = {"id": 2, "name": "Карта 2", "upright_meaning": "Прямое значение 2", "reversed_meaning": "Перевернутое значение 2"}
        self.mock_get_random_card.side_effect = [(card1, False), (card2, True)]
        
        # Настройка мока для генерации интерпретации
        self.mock_generate_response.return_value = "Интерпретация расклада"
        
        # Инициализируем контекст
        self.context.user_data = {
            'complex_reading': {
                'user_id': self.user.id,
                'questions': ["Вопрос 1", "Вопрос 2"],
                'situation': "Моя ситуация"
            }
        }
        
        # Мокируем создание чтения
        self.mock_reading_model.create_reading.return_value = "reading_id_123"
        
        with patch('complex_reading_handler.format_questions_and_cards') as mock_format:
            mock_format.return_value = "Форматированные вопросы и карты"
            
            result = await button_handler(self.update, self.context)
            
            # Проверяем вызов метода answer
            self.callback_query.answer.assert_called_once()
            
            # Проверяем вызов get_random_card для каждого вопроса
            self.assertEqual(self.mock_get_random_card.call_count, 2)
            
            # Проверяем вызов format_questions_and_cards
            mock_format.assert_called_once()
            
            # Проверяем вызов generate_response для интерпретации
            self.mock_generate_response.assert_called_once()
            
            # Проверяем создание записи о чтении
            self.mock_reading_model.create_reading.assert_called_once()
            
            # Проверяем очистку данных расклада из контекста
            self.assertNotIn('complex_reading', self.context.user_data)
            
            # Проверяем возвращаемое состояние
            self.assertEqual(result, ConversationHandler.END)
    
    @pytest.mark.asyncio
    async def test_cancel(self):
        """Тест отмены расклада."""
        # Инициализируем контекст
        self.context.user_data = {'complex_reading': {'user_id': self.user.id}}
        
        result = await cancel(self.update, self.context)
        
        # Проверяем очистку данных расклада из контекста
        self.assertNotIn('complex_reading', self.context.user_data)
        
        # Проверяем отправку сообщения пользователю
        self.message.reply_text.assert_called_once()
        
        # Проверяем возвращаемое состояние
        self.assertEqual(result, ConversationHandler.END)


if __name__ == '__main__':
    unittest.main()