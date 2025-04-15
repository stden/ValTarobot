"""
Тесты для модуля обработки запросов к OpenAI (gpt_handler.py).
"""
import unittest
from unittest.mock import patch, MagicMock

import gpt_handler
from dynamo_models import OpenAIPromptModel


class TestGptHandler(unittest.TestCase):
    """Тесты для модуля обработки запросов к OpenAI."""

    @patch('gpt_handler.openai')
    @patch('gpt_handler.OpenAIPromptModel')
    def test_get_openai_prompt(self, mock_prompt_model, mock_openai):
        """Тест получения промпта из базы данных."""
        # Настраиваем мок для модели промпта
        mock_prompt = MagicMock()
        mock_prompt.prompt = "Это тестовый промпт для {placeholder}"
        mock_prompt_model.get_prompt.return_value = mock_prompt
        
        # Вызываем функцию получения промпта
        result = gpt_handler.get_openai_prompt("test_prompt", placeholder="теста")
        
        # Проверяем результат
        self.assertEqual(result, "Это тестовый промпт для теста")
        mock_prompt_model.get_prompt.assert_called_once_with("test_prompt")

    @patch('gpt_handler.openai')
    @patch('gpt_handler.OpenAIPromptModel')
    def test_get_openai_prompt_fallback(self, mock_prompt_model, mock_openai):
        """Тест получения запасного промпта при отсутствии в базе данных."""
        # Настраиваем мок для имитации отсутствия промпта
        mock_prompt_model.get_prompt.side_effect = OpenAIPromptModel.DoesNotExist()
        
        # Вызываем функцию получения промпта
        result = gpt_handler.get_openai_prompt("nonexistent_prompt", fallback="Запасной промпт")
        
        # Проверяем результат
        self.assertEqual(result, "Запасной промпт")
        mock_prompt_model.get_prompt.assert_called_once_with("nonexistent_prompt")

    @patch('gpt_handler.openai')
    @patch('gpt_handler.get_openai_prompt')
    def test_interpret_cards(self, mock_get_prompt, mock_openai):
        """Тест интерпретации карт с использованием OpenAI."""
        # Настраиваем карты для интерпретации
        cards = [
            {"name": "Шут", "is_reversed": False, "position": "Прошлое"},
            {"name": "Маг", "is_reversed": True, "position": "Настоящее"},
            {"name": "Императрица", "is_reversed": False, "position": "Будущее"}
        ]
        
        # Настраиваем моки
        mock_get_prompt.return_value = "Промпт для интерпретации карт"
        mock_completion = MagicMock()
        mock_completion.choices[0].message.content = "Интерпретация карт от OpenAI"
        mock_openai.chat.completions.create.return_value = mock_completion
        
        # Вызываем функцию интерпретации
        result = gpt_handler.interpret_cards(cards, "Какой-то вопрос")
        
        # Проверяем результат
        self.assertEqual(result, "Интерпретация карт от OpenAI")
        mock_get_prompt.assert_called_once()
        mock_openai.chat.completions.create.assert_called_once()
        
        # Проверяем, что в запросе передана информация о картах
        call_args = mock_openai.chat.completions.create.call_args[1]
        self.assertIn("messages", call_args)
        messages = call_args["messages"]
        message_content = messages[0]["content"]
        self.assertIn("Шут", message_content)
        self.assertIn("Маг", message_content)
        self.assertIn("Императрица", message_content)

    @patch('gpt_handler.openai')
    @patch('gpt_handler.get_openai_prompt')
    def test_interpret_three_card_spread(self, mock_get_prompt, mock_openai):
        """Тест интерпретации расклада из трех карт."""
        # Настраиваем карты и вопрос
        cards = [
            {"name": "Шут", "is_reversed": False, "position": "Прошлое"},
            {"name": "Маг", "is_reversed": True, "position": "Настоящее"},
            {"name": "Императрица", "is_reversed": False, "position": "Будущее"}
        ]
        question = "Что меня ждет в будущем?"
        
        # Настраиваем моки
        mock_get_prompt.return_value = "Промпт для расклада трех карт"
        mock_completion = MagicMock()
        mock_completion.choices[0].message.content = "Интерпретация расклада Три карты"
        mock_openai.chat.completions.create.return_value = mock_completion
        
        # Вызываем функцию интерпретации
        result = gpt_handler.interpret_three_card_spread(cards, question)
        
        # Проверяем результат
        self.assertEqual(result, "Интерпретация расклада Три карты")
        mock_get_prompt.assert_called_once_with("three_card_spread", fallback=gpt_handler.DEFAULT_THREE_CARD_PROMPT)
        mock_openai.chat.completions.create.assert_called_once()
    
    @patch('gpt_handler.openai')
    @patch('gpt_handler.get_openai_prompt')
    def test_interpret_celtic_cross(self, mock_get_prompt, mock_openai):
        """Тест интерпретации расклада Кельтский крест."""
        # Настраиваем карты и вопрос
        cards = [
            {"name": "Шут", "is_reversed": False, "position": "Текущая ситуация"},
            {"name": "Маг", "is_reversed": True, "position": "Препятствие"},
            {"name": "Императрица", "is_reversed": False, "position": "Идеал или цель"},
            {"name": "Император", "is_reversed": True, "position": "Основа ситуации"},
            {"name": "Жрец", "is_reversed": False, "position": "Уходящее прошлое"},
            {"name": "Влюбленные", "is_reversed": True, "position": "Ближайшее будущее"},
            {"name": "Колесница", "is_reversed": False, "position": "Вы сами"},
            {"name": "Сила", "is_reversed": True, "position": "Влияние окружения"},
            {"name": "Отшельник", "is_reversed": False, "position": "Надежды и страхи"},
            {"name": "Колесо Фортуны", "is_reversed": True, "position": "Окончательный результат"}
        ]
        question = "Как разрешится сложная ситуация на работе?"
        
        # Настраиваем моки
        mock_get_prompt.return_value = "Промпт для Кельтского креста"
        mock_completion = MagicMock()
        mock_completion.choices[0].message.content = "Интерпретация расклада Кельтский крест"
        mock_openai.chat.completions.create.return_value = mock_completion
        
        # Вызываем функцию интерпретации
        result = gpt_handler.interpret_celtic_cross(cards, question)
        
        # Проверяем результат
        self.assertEqual(result, "Интерпретация расклада Кельтский крест")
        mock_get_prompt.assert_called_once_with("celtic_cross", fallback=gpt_handler.DEFAULT_CELTIC_CROSS_PROMPT)
        mock_openai.chat.completions.create.assert_called_once()
    
    @patch('gpt_handler.openai')
    @patch('gpt_handler.get_openai_prompt')
    def test_generate_analytical_questions(self, mock_get_prompt, mock_openai):
        """Тест генерации аналитических вопросов для комплексного расклада."""
        # Настраиваем описание ситуации
        situation = "Я хочу понять, как будет развиваться моя карьера в ближайшие месяцы"
        
        # Настраиваем моки
        mock_get_prompt.return_value = "Промпт для генерации вопросов"
        mock_completion = MagicMock()
        mock_completion.choices[0].message.content = '["Как будет развиваться моя карьера?", "Какие препятствия могут возникнуть?", "Как мне преодолеть эти препятствия?"]'
        mock_openai.chat.completions.create.return_value = mock_completion
        
        # Вызываем функцию генерации вопросов
        result = gpt_handler.generate_analytical_questions(situation)
        
        # Проверяем результат
        self.assertEqual(len(result), 3)
        self.assertEqual(result[0], "Как будет развиваться моя карьера?")
        self.assertEqual(result[1], "Какие препятствия могут возникнуть?")
        self.assertEqual(result[2], "Как мне преодолеть эти препятствия?")
        
        mock_get_prompt.assert_called_once_with("analytical_questions", fallback=gpt_handler.DEFAULT_ANALYTICAL_QUESTIONS_PROMPT)
        mock_openai.chat.completions.create.assert_called_once()
    
    @patch('gpt_handler.openai')
    @patch('gpt_handler.get_openai_prompt')
    def test_interpret_complex_reading(self, mock_get_prompt, mock_openai):
        """Тест интерпретации комплексного расклада."""
        # Настраиваем вопросы и карты
        questions = ["Вопрос 1", "Вопрос 2", "Вопрос 3"]
        cards = [
            {"name": "Шут", "is_reversed": False, "position": "Вопрос 1"},
            {"name": "Маг", "is_reversed": True, "position": "Вопрос 2"},
            {"name": "Императрица", "is_reversed": False, "position": "Вопрос 3"}
        ]
        
        # Настраиваем моки
        mock_get_prompt.return_value = "Промпт для комплексного расклада"
        mock_completion = MagicMock()
        mock_completion.choices[0].message.content = "Интерпретация комплексного расклада"
        mock_openai.chat.completions.create.return_value = mock_completion
        
        # Вызываем функцию интерпретации
        result = gpt_handler.interpret_complex_reading(questions, cards)
        
        # Проверяем результат
        self.assertEqual(result, "Интерпретация комплексного расклада")
        mock_get_prompt.assert_called_once_with("complex_reading", fallback=gpt_handler.DEFAULT_COMPLEX_READING_PROMPT)
        mock_openai.chat.completions.create.assert_called_once()


if __name__ == '__main__':
    unittest.main()