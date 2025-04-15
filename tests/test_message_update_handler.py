#!/usr/bin/env python3
"""
Тест для проверки обработки ошибок при обновлении сообщений.
"""
import os
import sys
import unittest
from unittest import mock

# Добавляем родительскую директорию в путь для импорта модулей
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import pytest
from telegram.error import BadRequest

# Импортируем тестируемую функцию
from dynamo_handlers import safe_edit_message_text


# Тест для проверки безопасного обновления сообщений
def test_safe_edit_no_change():
    """
    Тестирует случай, когда текст сообщения не изменился.
    """
    # Создаем моки
    context = mock.MagicMock()
    context.bot = mock.MagicMock()
    query = mock.MagicMock()
    
    # Устанавливаем текст сообщения
    query.message.text = "Исходное сообщение"
    
    # Вызываем функцию с тем же текстом
    result = safe_edit_message_text(
        query=query,
        context=context,
        text="Исходное сообщение"
    )
    
    # Проверяем, что функция вернула False (сообщение не изменилось)
    assert result == False
    
    # Проверяем, что edit_message_text не вызывался
    context.bot.edit_message_text.assert_not_called()


def test_safe_edit_with_change():
    """
    Тестирует случай, когда текст сообщения изменился.
    """
    # Создаем моки
    context = mock.MagicMock()
    context.bot = mock.MagicMock()
    query = mock.MagicMock()
    
    # Устанавливаем текст сообщения
    query.message.text = "Исходное сообщение"
    
    # Вызываем функцию с новым текстом
    result = safe_edit_message_text(
        query=query,
        context=context,
        text="Новое сообщение"
    )
    
    # Проверяем, что функция вернула True (сообщение изменилось)
    assert result == True
    
    # Проверяем, что edit_message_text вызывался с правильными параметрами
    context.bot.edit_message_text.assert_called_once()
    args, kwargs = context.bot.edit_message_text.call_args
    assert kwargs.get('text') == "Новое сообщение"
    assert kwargs.get('chat_id') == query.message.chat_id
    assert kwargs.get('message_id') == query.message.message_id


def test_safe_edit_badrequest_error():
    """
    Тестирует обработку ошибки BadRequest при обновлении сообщения.
    """
    # Создаем моки
    context = mock.MagicMock()
    context.bot = mock.MagicMock()
    query = mock.MagicMock()
    
    # Устанавливаем текст сообщения
    query.message.text = "Исходное сообщение"
    
    # Настраиваем edit_message_text, чтобы он вызывал исключение
    context.bot.edit_message_text.side_effect = BadRequest("Message is not modified")
    
    # Вызываем функцию с новым текстом
    result = safe_edit_message_text(
        query=query,
        context=context,
        text="Новое сообщение"
    )
    
    # Проверяем, что функция вернула False (ошибка обработана)
    assert result == False
    
    # Проверяем, что edit_message_text вызывался
    context.bot.edit_message_text.assert_called_once()


def test_safe_edit_other_error():
    """
    Тестирует обработку других ошибок при обновлении сообщения.
    """
    # Создаем моки
    context = mock.MagicMock()
    context.bot = mock.MagicMock()
    query = mock.MagicMock()
    
    # Устанавливаем текст сообщения
    query.message.text = "Исходное сообщение"
    
    # Настраиваем edit_message_text, чтобы он вызывал другое исключение
    context.bot.edit_message_text.side_effect = Exception("Другая ошибка")
    
    # Вызываем функцию с новым текстом и проверяем, что исключение пробрасывается
    with pytest.raises(Exception) as excinfo:
        safe_edit_message_text(
            query=query,
            context=context,
            text="Новое сообщение"
        )
    
    # Проверяем, что это правильное исключение
    assert "Другая ошибка" in str(excinfo.value)


# Запустить тесты
if __name__ == "__main__":
    pytest.main(["-xvs", __file__])