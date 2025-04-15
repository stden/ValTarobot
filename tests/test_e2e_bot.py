#!/usr/bin/env python3
"""
End-to-end тесты для Telegram бота.
Эти тесты проверяют основные потоки взаимодействия с ботом,
имитируя действия пользователя.
"""
import asyncio
import datetime
import json
import os
import sys
import unittest
from unittest import mock

# Добавляем родительскую директорию в путь для импорта модулей
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import pytest
from telegram import Chat, Message, Update, User, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import Application, CallbackContext

# Импортируем нужные модули из проекта
from dynamo_handlers import start_command, help_command, daily_command, button_handler, history_command
from dynamo_models import UserModel, ReadingModel
from dynamo_bot_texts import get_text
from complex_reading_handler import start_complex_reading, process_situation, button_handler as complex_button_handler
from bot import create_bot_application

# Мок-объекты для имитации работы с DynamoDB
class MockUserModel:
    user_id = None
    username = None
    first_name = None
    last_name = None
    
    @classmethod
    def get(cls, user_id):
        user = MockUserModel()
        user.user_id = user_id
        user.username = "test_user"
        user.first_name = "Test"
        user.last_name = "User"
        return user
    
    def save(self):
        pass

class MockReadingModel:
    user_id = None
    reading_id = None
    reading_type = None
    question = None
    cards = []
    created_at = None
    
    @classmethod
    def create(cls, **kwargs):
        reading = MockReadingModel()
        for key, value in kwargs.items():
            setattr(reading, key, value)
        return reading
    
    def save(self):
        pass

# Мок для получения текстов бота
def mock_get_text(key, **kwargs):
    texts = {
        "start_welcome": "Привет! Я бот для гадания на Таро. Нажми /help для получения справки.\n\n🧙‍♀️ Выбери вариант расклада, который тебе интересен:",
        "help_text": "Я бот для гадания на картах Таро. Вот доступные команды:\n\n/start - Начать работу с ботом\n/help - Показать эту справку\n/daily - Получить карту дня\n/history - Посмотреть историю раскладов",
        "daily_already_received": "Ты уже получил карту дня. Следующую карту можно получить завтра.",
        "daily_card_intro": "Твоя карта дня: {card_name}",
        "reading_history_empty": "У тебя пока нет истории раскладов.",
        "reading_history_intro": "Вот твои последние расклады:",
        "reading_history_item": "{date}: {reading_type} - {cards}",
        "complex_welcome": "Добро пожаловать в комплексный расклад! Опиши свою ситуацию или вопрос подробно, чтобы получить максимально точный расклад.",
        "complex_refining": "На основе твоего описания, я предлагаю следующие вопросы для анализа. Выбери те, которые тебе подходят:",
        "complex_drawing": "Отлично! Сейчас я сделаю расклад на выбранные вопросы...",
        "complex_interpretation": "Вот интерпретация твоего расклада:",
        "complex_cancel": "Комплексный расклад отменен."
    }
    text = texts.get(key, f"Missing text: {key}")
    if kwargs:
        try:
            return text.format(**kwargs)
        except KeyError:
            return text
    return text

# Фикстура для создания объекта Update для тестирования
@pytest.fixture
def mock_update():
    user = User(id=1234, first_name="Test", last_name="User", is_bot=False, username="test_user")
    chat = Chat(id=1234, type='private', username="test_user", first_name="Test", last_name="User")
    message = Message(
        message_id=1,
        date=datetime.datetime.now(),
        chat=chat,
        from_user=user,
        text="/start",
    )
    return Update(update_id=1, message=message)

# Фикстура для создания объекта контекста
@pytest.fixture
def mock_context():
    application = Application.builder().token("123456:ABC-DEF1234ghIkl-zyx57W2v1u123ew11").build()
    return CallbackContext(application=application)

# Патчи для мокирования функций, работающих с DynamoDB
@pytest.fixture(autouse=True)
def mock_dynamodb():
    with mock.patch('dynamo_handlers.UserModel', MockUserModel), \
         mock.patch('dynamo_handlers.ReadingModel', MockReadingModel), \
         mock.patch('dynamo_handlers.get_text', mock_get_text), \
         mock.patch('dynamo_handlers.get_card_by_id', return_value={"name": "Маг", "meaning_up": "Мастерство, сила воли"}), \
         mock.patch('complex_reading_handler.get_text', mock_get_text), \
         mock.patch('dynamo_tarot_data.get_random_card', return_value={"id": 1, "name": "Маг", "meaning_up": "Мастерство, сила воли"}), \
         mock.patch('gpt_handler.get_openai_response', return_value="Это карта мастерства и силы воли."), \
         mock.patch('dynamo_tarot_data.check_daily_card', return_value=(False, None)):
        yield

# Тесты
@pytest.mark.asyncio
async def test_start_command(mock_update, mock_context):
    """Тест команды /start"""
    await start_command(mock_update, mock_context)
    
    # Проверяем, что бот ответил приветственным сообщением
    mock_context.application.bot.send_message.assert_called_once()
    args, kwargs = mock_context.application.bot.send_message.call_args
    assert kwargs['text'].startswith("Привет! Я бот для гадания на Таро")
    
    # Проверяем, что отправлена клавиатура с кнопками
    assert 'reply_markup' in kwargs
    keyboard = kwargs['reply_markup'].inline_keyboard
    assert len(keyboard) > 0
    assert "Карта дня" in keyboard[0][0].text

@pytest.mark.asyncio
async def test_help_command(mock_update, mock_context):
    """Тест команды /help"""
    await help_command(mock_update, mock_context)
    
    # Проверяем, что бот ответил справкой
    mock_context.application.bot.send_message.assert_called_once()
    args, kwargs = mock_context.application.bot.send_message.call_args
    assert "Я бот для гадания на картах Таро" in kwargs['text']
    assert "/start" in kwargs['text']
    assert "/daily" in kwargs['text']

@pytest.mark.asyncio
async def test_daily_command(mock_update, mock_context):
    """Тест команды /daily"""
    await daily_command(mock_update, mock_context)
    
    # Проверяем, что бот отправил карту дня
    assert mock_context.application.bot.send_photo.called or mock_context.application.bot.send_message.called
    
    if mock_context.application.bot.send_photo.called:
        args, kwargs = mock_context.application.bot.send_photo.call_args
        assert "Твоя карта дня" in kwargs.get('caption', '')
    else:
        args, kwargs = mock_context.application.bot.send_message.call_args
        assert "Твоя карта дня" in kwargs['text']

@pytest.mark.asyncio
async def test_history_command_empty(mock_update, mock_context):
    """Тест команды /history при пустой истории"""
    # Мокаем метод scan для ReadingModel, чтобы вернуть пустой список
    with mock.patch('dynamo_handlers.ReadingModel.scan', return_value=[]):
        await history_command(mock_update, mock_context)
        
        # Проверяем, что бот сообщил о пустой истории
        mock_context.application.bot.send_message.assert_called_once()
        args, kwargs = mock_context.application.bot.send_message.call_args
        assert "У тебя пока нет истории раскладов" in kwargs['text']

@pytest.mark.asyncio
async def test_complex_reading_start(mock_update, mock_context):
    """Тест начала комплексного расклада"""
    # Подготавливаем сообщение с командой /complex
    mock_update.message.text = "/complex"
    
    await start_complex_reading(mock_update, mock_context)
    
    # Проверяем, что бот запросил описание ситуации
    mock_context.application.bot.send_message.assert_called_once()
    args, kwargs = mock_context.application.bot.send_message.call_args
    assert "Добро пожаловать в комплексный расклад" in kwargs['text']

@pytest.mark.asyncio
async def test_complex_reading_situation(mock_update, mock_context):
    """Тест обработки ситуации в комплексном раскладе"""
    # Подготавливаем сообщение с описанием ситуации
    mock_update.message.text = "Я хочу понять, как развивать свою карьеру в ближайшие полгода"
    
    # Мокаем запрос к GPT для генерации вопросов
    with mock.patch('complex_reading_handler.get_complex_questions', return_value=[
        "Какие навыки вам стоит развивать?",
        "Какие возможности открываются перед вами?",
        "Какие препятствия могут возникнуть?"
    ]):
        # Устанавливаем состояние разговора
        mock_context.user_data = {}
        mock_context.user_data['waiting_for_situation'] = True
        
        await process_situation(mock_update, mock_context)
        
        # Проверяем, что бот предложил вопросы для анализа
        mock_context.application.bot.send_message.assert_called_once()
        args, kwargs = mock_context.application.bot.send_message.call_args
        assert "На основе твоего описания" in kwargs['text']
        
        # Проверяем, что отправлены кнопки для выбора вопросов
        assert 'reply_markup' in kwargs
        assert isinstance(kwargs['reply_markup'], InlineKeyboardMarkup)

@pytest.mark.asyncio
async def test_button_handler(mock_update, mock_context):
    """Тест обработки нажатия кнопки"""
    # Создаем объект CallbackQuery
    user = User(id=1234, first_name="Test", last_name="User", is_bot=False, username="test_user")
    chat = Chat(id=1234, type='private', username="test_user", first_name="Test", last_name="User")
    message = Message(
        message_id=1,
        date=datetime.datetime.now(),
        chat=chat,
        from_user=user,
        text="Выбери вариант расклада",
    )
    
    # Создаем клавиатуру
    keyboard = [
        [InlineKeyboardButton("Карта дня", callback_data="daily")],
        [InlineKeyboardButton("Индивидуальный расклад", callback_data="custom")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    message.reply_markup = reply_markup
    
    # Создаем callback_query для нажатия на кнопку "daily"
    mock_update.callback_query = mock.MagicMock()
    mock_update.callback_query.data = "daily"
    mock_update.callback_query.message = message
    mock_update.callback_query.from_user = user
    
    await button_handler(mock_update, mock_context)
    
    # Проверяем, что callback_query был отвечен
    mock_update.callback_query.answer.assert_called_once()
    
    # Проверяем, что сообщение было изменено или отправлено новое
    assert mock_context.application.bot.edit_message_text.called or mock_context.application.bot.send_message.called

# Функция для запуска всех тестов
def run_tests():
    """Запускает end-to-end тесты"""
    pytest.main(['-xvs', 'tests/test_e2e_bot.py'])

if __name__ == "__main__":
    run_tests()