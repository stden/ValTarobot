"""
Тесты для модуля продвинутых раскладов Таро (advanced_layouts.py).
"""
import unittest
from unittest.mock import patch, MagicMock, AsyncMock

from telegram import Update, User, Chat, Message, CallbackQuery
from telegram.ext import ContextTypes, CallbackContext

import advanced_layouts


class TestAdvancedLayouts(unittest.TestCase):
    """Тесты для модуля продвинутых раскладов Таро."""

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

    @patch('advanced_layouts.dynamo_bot_texts.get_text')
    @patch('advanced_layouts.register_user')
    async def test_start_advanced_layout(self, mock_register_user, mock_get_text):
        """Тест начала выбора продвинутого расклада."""
        # Настраиваем моки
        mock_register_user.return_value = True
        mock_get_text.return_value = "Выберите тип расклада"
        
        # Вызываем функцию начала выбора расклада
        result = await advanced_layouts.start_advanced_layout(self.update, self.context)
        
        # Проверяем результат
        self.assertEqual(result, advanced_layouts.LAYOUT_SELECTION)
        mock_register_user.assert_called_once()
        mock_get_text.assert_called_once()
        self.context.bot.send_message.assert_called_once()
        
        # Проверяем, что заголовок с выбором расклада отправлен пользователю
        call_args = self.context.bot.send_message.call_args[1]
        self.assertEqual(call_args['chat_id'], 12345)
        self.assertEqual(call_args['text'], "Выберите тип расклада")
        self.assertIn('reply_markup', call_args)

    @patch('advanced_layouts.dynamo_bot_texts.get_text')
    async def test_select_layout_three_card(self, mock_get_text):
        """Тест выбора расклада 'Три карты'."""
        # Настраиваем Update для имитации колбэка
        callback_query = MagicMock(spec=CallbackQuery)
        callback_query.data = "three_card"
        callback_query.message = self.message
        self.update.callback_query = callback_query
        
        # Настраиваем моки
        mock_get_text.return_value = "Задайте вопрос для расклада 'Три карты'"
        
        # Вызываем функцию выбора расклада
        result = await advanced_layouts.select_layout(self.update, self.context)
        
        # Проверяем результат
        self.assertEqual(result, advanced_layouts.QUESTION_INPUT)
        mock_get_text.assert_called_once()
        callback_query.answer.assert_called_once()
        
        # Проверяем, что в user_data сохранен тип расклада
        self.assertEqual(self.context.user_data.get('layout_type'), 'three_card')
        
        # Проверяем, что сообщение с запросом вопроса отправлено
        self.context.bot.edit_message_text.assert_called_once()

    @patch('advanced_layouts.dynamo_bot_texts.get_text')
    async def test_select_layout_celtic_cross(self, mock_get_text):
        """Тест выбора расклада 'Кельтский крест'."""
        # Настраиваем Update для имитации колбэка
        callback_query = MagicMock(spec=CallbackQuery)
        callback_query.data = "celtic_cross"
        callback_query.message = self.message
        self.update.callback_query = callback_query
        
        # Настраиваем моки
        mock_get_text.return_value = "Задайте вопрос для расклада 'Кельтский крест'"
        
        # Вызываем функцию выбора расклада
        result = await advanced_layouts.select_layout(self.update, self.context)
        
        # Проверяем результат
        self.assertEqual(result, advanced_layouts.QUESTION_INPUT)
        mock_get_text.assert_called_once()
        callback_query.answer.assert_called_once()
        
        # Проверяем, что в user_data сохранен тип расклада
        self.assertEqual(self.context.user_data.get('layout_type'), 'celtic_cross')
        
        # Проверяем, что сообщение с запросом вопроса отправлено
        self.context.bot.edit_message_text.assert_called_once()

    @patch('advanced_layouts.dynamo_tarot_data.get_random_card')
    @patch('advanced_layouts.dynamo_bot_texts.get_text')
    @patch('advanced_layouts.gpt_handler.interpret_three_card_spread')
    async def test_process_three_card_question(self, mock_interpret, mock_get_text, mock_get_random_card):
        """Тест обработки вопроса для расклада 'Три карты'."""
        # Настраиваем контекст
        self.context.user_data = {'layout_type': 'three_card'}
        self.message.text = "Что меня ждет в ближайшем будущем?"
        
        # Настраиваем моки карт
        mock_get_random_card.side_effect = [
            ({'id': 1, 'name': 'Шут', 'image_url': None, 'upright_meaning': 'Начало', 'reversed_meaning': 'Риск'}, False),
            ({'id': 2, 'name': 'Маг', 'image_url': None, 'upright_meaning': 'Сила воли', 'reversed_meaning': 'Манипуляция'}, True),
            ({'id': 3, 'name': 'Императрица', 'image_url': None, 'upright_meaning': 'Изобилие', 'reversed_meaning': 'Блокировка'}, False)
        ]
        
        # Настраиваем моки текстов
        mock_get_text.return_value = "Ваш расклад готов"
        
        # Настраиваем мок интерпретации
        mock_interpret.return_value = "Интерпретация расклада Три карты"
        
        # Вызываем функцию обработки вопроса
        result = await advanced_layouts.process_three_card_question(self.update, self.context)
        
        # Проверяем результат
        self.assertEqual(result, advanced_layouts.ConversationHandler.END)
        
        # Проверяем вызовы функций
        self.assertEqual(mock_get_random_card.call_count, 3)
        mock_interpret.assert_called_once()
        self.context.bot.send_message.assert_called()
        
        # Проверяем, что вопрос и карты сохранены в контексте
        self.assertEqual(self.context.user_data['question'], "Что меня ждет в ближайшем будущем?")
        self.assertEqual(len(self.context.user_data['cards']), 3)

    @patch('advanced_layouts.dynamo_bot_texts.get_text')
    async def test_cancel(self, mock_get_text):
        """Тест отмены расклада."""
        # Настраиваем моки
        mock_get_text.return_value = "Расклад отменен"
        
        # Вызываем функцию отмены
        result = await advanced_layouts.cancel(self.update, self.context)
        
        # Проверяем результат
        self.assertEqual(result, advanced_layouts.ConversationHandler.END)
        mock_get_text.assert_called_once()
        self.context.bot.send_message.assert_called_once()
        
        # Проверяем, что данные пользователя очищены
        self.assertEqual(self.context.user_data, {})


if __name__ == '__main__':
    unittest.main()