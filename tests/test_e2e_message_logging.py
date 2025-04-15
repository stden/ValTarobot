#!/usr/bin/env python3
"""
End-to-end тесты логирования сообщений.
Проверяет интеграцию между обработчиками бота и функционалом логирования сообщений.
"""
import asyncio
import datetime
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
from dynamo_handlers import start_command, help_command, button_handler
from dynamo_models import UserModel, UserMessageModel
from dynamo_bot_texts import get_text

# Хранилище для мок-данных
test_data = {
    'users': [],
    'messages': []
}


# Мок-класс для UserMessageModel
class MockUserMessageModel:
    message_id = None
    telegram_id = None
    chat_id = None
    message_text = None
    message_type = None
    timestamp = None
    is_bot_message = None
    response_to = None
    additional_data = None
    
    def __init__(self, **kwargs):
        for key, value in kwargs.items():
            setattr(self, key, value)
            
    def save(self):
        # Добавляем сообщение в тестовое хранилище
        test_data['messages'].append({
            'message_id': self.message_id,
            'telegram_id': self.telegram_id,
            'chat_id': self.chat_id,
            'message_text': self.message_text,
            'message_type': self.message_type,
            'timestamp': self.timestamp,
            'is_bot_message': self.is_bot_message,
            'response_to': self.response_to,
            'additional_data': self.additional_data
        })
        return self
        
    @classmethod
    def save_user_message(cls, telegram_id, chat_id, message_text, 
                          message_type="text", additional_data=None):
        """Мок метода save_user_message"""
        mock_message = MockUserMessageModel(
            message_id=f"user_{len(test_data['messages'])}",
            telegram_id=telegram_id,
            chat_id=chat_id,
            message_text=message_text,
            message_type=message_type,
            timestamp=datetime.datetime.now(),
            is_bot_message=False,
            response_to=None,
            additional_data=additional_data or {}
        )
        mock_message.save()
        return mock_message
        
    @classmethod
    def save_bot_message(cls, telegram_id, chat_id, message_text, 
                         message_type="text", additional_data=None):
        """Мок метода save_bot_message"""
        mock_message = MockUserMessageModel(
            message_id=f"bot_{len(test_data['messages'])}",
            telegram_id=telegram_id,
            chat_id=chat_id,
            message_text=message_text,
            message_type=message_type,
            timestamp=datetime.datetime.now(),
            is_bot_message=True,
            response_to=None,
            additional_data=additional_data or {}
        )
        mock_message.save()
        return mock_message
        
    @classmethod
    def get_all_messages(cls):
        """Получить все сообщения из тестового хранилища"""
        return test_data['messages']
        
    @classmethod
    def clear_messages(cls):
        """Очистить тестовое хранилище"""
        test_data['messages'] = []


# Мок для UserModel
class MockUserModel:
    telegram_id = None
    username = None
    first_name = None
    last_name = None
    display_name = None
    gender = None
    onboarding_completed = None
    
    @classmethod
    def get_or_create(cls, telegram_id, **kwargs):
        # Поиск пользователя в тестовых данных
        for user in test_data['users']:
            if user['telegram_id'] == telegram_id:
                mock_user = MockUserModel()
                for key, value in user.items():
                    setattr(mock_user, key, value)
                return mock_user
                
        # Если пользователь не найден, создаем нового
        mock_user = MockUserModel()
        mock_user.telegram_id = telegram_id
        for key, value in kwargs.items():
            setattr(mock_user, key, value)
            
        # Добавляем пользователя в тестовые данные
        user_data = {
            'telegram_id': telegram_id,
            'username': kwargs.get('username'),
            'first_name': kwargs.get('first_name'),
            'last_name': kwargs.get('last_name'),
            'display_name': kwargs.get('display_name'),
            'gender': kwargs.get('gender'),
            'onboarding_completed': kwargs.get('onboarding_completed', False)
        }
        test_data['users'].append(user_data)
        return mock_user
        
    def save(self):
        # Обновляем пользователя в тестовых данных
        for user in test_data['users']:
            if user['telegram_id'] == self.telegram_id:
                user['username'] = self.username
                user['first_name'] = self.first_name
                user['last_name'] = self.last_name
                user['display_name'] = self.display_name
                user['gender'] = self.gender
                user['onboarding_completed'] = self.onboarding_completed
                break
        return self


# Мок для get_text
def mock_get_text(key, **kwargs):
    texts = {
        "start_welcome": "Привет! Я бот для гадания на Таро. Нажми /help для получения справки.\n\n🧙‍♀️ Выбери вариант расклада, который тебе интересен:",
        "help_text": "Я бот для гадания на картах Таро. Вот доступные команды:\n\n/start - Начать работу с ботом\n/help - Показать эту справку\n/daily - Получить карту дня\n/history - Посмотреть историю раскладов",
        "daily_already_received": "Ты уже получил карту дня. Следующую карту можно получить завтра.",
        "daily_card_intro": "Твоя карта дня: {card_name}",
        "reading_history_empty": "У тебя пока нет истории раскладов.",
        "reading_history_intro": "Вот твои последние расклады:",
        "reading_history_item": "{date}: {reading_type} - {cards}",
        "complex_welcome": "Добро пожаловать в комплексный расклад! Опиши свою ситуацию или вопрос подробно, чтобы получить максимально точный расклад."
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
    
    # Добавляем моки для методов send_message и отслеживания их вызовов
    application.bot = mock.MagicMock()
    application.bot.send_message = mock.MagicMock()
    application.bot.edit_message_text = mock.MagicMock()
    application.bot.send_photo = mock.MagicMock()
    
    context = CallbackContext(application=application)
    context.user_data = {}
    return context


# Патчи для мокирования функций, работающих с DynamoDB
@pytest.fixture(autouse=True)
def mock_dynamodb():
    """Мокируем функции для работы с DynamoDB"""
    # Очищаем тестовые данные перед каждым тестом
    test_data['users'] = []
    test_data['messages'] = []
    
    with mock.patch('dynamo_handlers.UserModel', MockUserModel), \
         mock.patch('dynamo_handlers.UserMessageModel', MockUserMessageModel), \
         mock.patch('dynamo_handlers.get_text', mock_get_text), \
         mock.patch('dynamo_models.UserMessageModel', MockUserMessageModel), \
         mock.patch('dynamo_bot_texts.get_text', mock_get_text):
        yield


# Тесты
@pytest.mark.asyncio
async def test_start_command_logging(mock_update, mock_context):
    """
    Тест логирования команды /start и ответа бота.
    """
    # Запускаем команду /start
    await start_command(mock_update, mock_context)
    
    # Проверяем, что сообщения были залогированы
    messages = MockUserMessageModel.get_all_messages()
    
    # Должно быть 2 сообщения: команда пользователя и ответ бота
    assert len(messages) == 2
    
    # Проверяем сообщение пользователя
    user_message = messages[0]
    assert user_message['telegram_id'] == 1234
    assert user_message['chat_id'] == 1234
    assert user_message['message_text'] == "/start"
    assert user_message['message_type'] == "command"
    assert user_message['is_bot_message'] == False
    
    # Проверяем ответ бота
    bot_message = messages[1]
    assert bot_message['telegram_id'] == 1234
    assert bot_message['chat_id'] == 1234
    assert "Привет! Я бот для гадания на Таро" in bot_message['message_text']
    assert bot_message['is_bot_message'] == True


@pytest.mark.asyncio
async def test_button_click_logging(mock_update, mock_context):
    """
    Тест логирования нажатия на кнопку и ответа бота.
    """
    # Очищаем сообщения
    MockUserMessageModel.clear_messages()
    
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
    
    # Вызываем обработчик кнопки
    await button_handler(mock_update, mock_context)
    
    # Проверяем, что сообщения были залогированы
    messages = MockUserMessageModel.get_all_messages()
    
    # Должно быть 2 сообщения: нажатие на кнопку и ответ бота
    assert len(messages) == 2
    
    # Проверяем сообщение пользователя (нажатие на кнопку)
    user_message = messages[0]
    assert user_message['telegram_id'] == 1234
    assert user_message['chat_id'] == 1234
    assert user_message['message_text'] == "daily"
    assert user_message['message_type'] == "callback"
    assert user_message['is_bot_message'] == False
    
    # Проверяем ответ бота
    bot_message = messages[1]
    assert bot_message['telegram_id'] == 1234
    assert bot_message['chat_id'] == 1234
    assert bot_message['is_bot_message'] == True


@pytest.mark.asyncio
async def test_help_command_with_logging(mock_update, mock_context):
    """
    Тест логирования команды /help и ответа бота.
    """
    # Очищаем сообщения
    MockUserMessageModel.clear_messages()
    
    # Изменяем текст сообщения на команду /help
    mock_update.message.text = "/help"
    
    # Запускаем команду /help
    await help_command(mock_update, mock_context)
    
    # Проверяем, что сообщения были залогированы
    messages = MockUserMessageModel.get_all_messages()
    
    # Должно быть 2 сообщения: команда пользователя и ответ бота
    assert len(messages) == 2
    
    # Проверяем сообщение пользователя
    user_message = messages[0]
    assert user_message['telegram_id'] == 1234
    assert user_message['chat_id'] == 1234
    assert user_message['message_text'] == "/help"
    assert user_message['message_type'] == "command"
    assert user_message['is_bot_message'] == False
    
    # Проверяем ответ бота
    bot_message = messages[1]
    assert bot_message['telegram_id'] == 1234
    assert bot_message['chat_id'] == 1234
    assert "Я бот для гадания на картах Таро" in bot_message['message_text']
    assert bot_message['is_bot_message'] == True


@pytest.mark.asyncio
async def test_complete_user_flow_with_logging():
    """
    End-to-end тест полного потока пользователя с логированием всех сообщений.
    """
    # Очищаем сообщения
    MockUserMessageModel.clear_messages()
    
    # Создаем объекты для тестирования
    user = User(id=5678, first_name="Alice", last_name="Smith", is_bot=False, username="alice_smith")
    chat = Chat(id=5678, type='private', username="alice_smith", first_name="Alice", last_name="Smith")
    
    # Создаем application и context
    application = Application.builder().token("123456:ABC-DEF1234ghIkl-zyx57W2v1u123ew11").build()
    application.bot = mock.MagicMock()
    application.bot.send_message = mock.MagicMock()
    application.bot.edit_message_text = mock.MagicMock()
    application.bot.send_photo = mock.MagicMock()
    
    context = CallbackContext(application=application)
    context.user_data = {}
    
    # Шаг 1: Пользователь отправляет команду /start
    message1 = Message(
        message_id=1,
        date=datetime.datetime.now(),
        chat=chat,
        from_user=user,
        text="/start",
    )
    update1 = Update(update_id=1, message=message1)
    await start_command(update1, context)
    
    # Шаг 2: Пользователь нажимает на кнопку "Карта дня"
    # Создаем callback_query
    message2 = Message(
        message_id=2,
        date=datetime.datetime.now(),
        chat=chat,
        from_user=user,
        text="Выбери вариант расклада",
    )
    
    # Добавляем клавиатуру
    keyboard = [
        [InlineKeyboardButton("Карта дня", callback_data="daily")],
        [InlineKeyboardButton("Индивидуальный расклад", callback_data="custom")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    message2.reply_markup = reply_markup
    
    # Создаем update для callback_query
    update2 = Update(update_id=2)
    update2.callback_query = mock.MagicMock()
    update2.callback_query.data = "daily"
    update2.callback_query.message = message2
    update2.callback_query.from_user = user
    
    # Вызываем обработчик
    await button_handler(update2, context)
    
    # Шаг 3: Пользователь отправляет команду /help
    message3 = Message(
        message_id=3,
        date=datetime.datetime.now(),
        chat=chat,
        from_user=user,
        text="/help",
    )
    update3 = Update(update_id=3, message=message3)
    await help_command(update3, context)
    
    # Проверяем, что все сообщения были залогированы
    messages = MockUserMessageModel.get_all_messages()
    
    # Должно быть 6 сообщений: 3 от пользователя и 3 от бота
    assert len(messages) == 6
    
    # Проверяем, что сообщения сохранены в правильном порядке и с правильными типами
    assert messages[0]['message_text'] == "/start"
    assert messages[0]['message_type'] == "command"
    assert messages[0]['is_bot_message'] == False
    
    assert messages[1]['is_bot_message'] == True  # Ответ бота на /start
    
    assert messages[2]['message_text'] == "daily"
    assert messages[2]['message_type'] == "callback"
    assert messages[2]['is_bot_message'] == False
    
    assert messages[3]['is_bot_message'] == True  # Ответ бота на нажатие кнопки
    
    assert messages[4]['message_text'] == "/help"
    assert messages[4]['message_type'] == "command"
    assert messages[4]['is_bot_message'] == False
    
    assert messages[5]['is_bot_message'] == True  # Ответ бота на /help


# Функция для запуска всех тестов
def run_tests():
    """Запускает end-to-end тесты логирования сообщений"""
    pytest.main(['-xvs', 'tests/test_e2e_message_logging.py'])

if __name__ == "__main__":
    run_tests()