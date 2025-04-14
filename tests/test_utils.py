import unittest
from unittest.mock import Mock, patch
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import random
from datetime import datetime, timedelta

from db import Base
from models import Card, User, Reading, ReadingCard, DailyReading, BotText
from utils import (
    get_or_create_user,
    random_card_selection,
    create_reading,
    format_card_meaning,
    check_daily_reading,
    update_daily_reading,
    get_user_history,
    format_reading_time_until_next
)

class TestUtils(unittest.TestCase):
    """Тесты для утилит бота."""

    def setUp(self):
        """Создание тестовой базы данных."""
        # Используем SQLite в памяти для тестов
        self.engine = create_engine('sqlite:///:memory:')
        Base.metadata.create_all(self.engine)
        Session = sessionmaker(bind=self.engine)
        self.session = Session()

        # Создаем тестовые данные
        self._create_test_data()

    def tearDown(self):
        """Очистка после тестов."""
        self.session.close()
        Base.metadata.drop_all(self.engine)

    def _create_test_data(self):
        """Создание тестовых данных для проверки функций."""
        # Создаем несколько карт
        cards = [
            Card(
                name="Шут",
                description="Карта символизирует начало пути",
                upright_meaning="Начало, новые возможности, спонтанность",
                reversed_meaning="Безрассудство, неосторожность, риск",
                image_url="https://example.com/fool.jpg"
            ),
            Card(
                name="Маг",
                description="Карта символизирует силу и контроль",
                upright_meaning="Мастерство, концентрация, воля",
                reversed_meaning="Манипуляция, обман, нереализованный потенциал",
                image_url="https://example.com/magician.jpg"
            ),
            Card(
                name="Верховная Жрица",
                description="Карта символизирует интуицию и тайны",
                upright_meaning="Интуиция, мудрость, тайные знания",
                reversed_meaning="Скрытые мотивы, поверхностность",
                image_url="https://example.com/priestess.jpg"
            ),
            Card(
                name="Императрица",
                description="Карта символизирует изобилие и творчество",
                upright_meaning="Плодородие, материнство, изобилие",
                reversed_meaning="Зависимость, блокировка творчества",
                image_url="https://example.com/empress.jpg"
            ),
            Card(
                name="Император",
                description="Карта символизирует власть и структуру",
                upright_meaning="Авторитет, структура, контроль",
                reversed_meaning="Доминирование, чрезмерный контроль",
                image_url="https://example.com/emperor.jpg"
            )
        ]
        self.session.add_all(cards)

        # Создаем пользователя
        self.user = User(
            telegram_id=12345,
            username="test_user",
            first_name="Тест",
            last_name="Тестович"
        )
        self.session.add(self.user)

        # Создаем тексты бота
        texts = [
            BotText(key="upright", text="Прямое положение"),
            BotText(key="reversed", text="Перевернутое положение"),
            BotText(key="card_meaning_format", text="Значение: {meaning}")
        ]
        self.session.add_all(texts)

        self.session.commit()

    def test_get_or_create_user(self):
        """Тест функции получения или создания пользователя."""
        # Создаем фейкового пользователя Telegram
        mock_tg_user = Mock()
        mock_tg_user.id = 67890
        mock_tg_user.username = "new_user"
        mock_tg_user.first_name = "Новый"
        mock_tg_user.last_name = "Пользователь"

        # Вызываем функцию
        new_user = get_or_create_user(self.session, mock_tg_user)

        # Проверяем, что пользователь создан
        self.assertEqual(new_user.telegram_id, 67890)
        self.assertEqual(new_user.username, "new_user")

        # Проверяем, что существующий пользователь получен без создания нового
        mock_tg_user.id = 12345  # ID существующего пользователя
        existing_user = get_or_create_user(self.session, mock_tg_user)
        self.assertEqual(existing_user.id, self.user.id)

    def test_random_card_selection(self):
        """Тест функции случайного выбора карт."""
        # Выбираем одну карту
        cards = random_card_selection(self.session, 1)
        self.assertEqual(len(cards), 1)
        self.assertIsInstance(cards[0], Card)

        # Выбираем две карты
        cards = random_card_selection(self.session, 2)
        self.assertEqual(len(cards), 2)
        self.assertNotEqual(cards[0].id, cards[1].id)  # Карты должны быть разные

    @patch('random.choice')
    def test_create_reading(self, mock_random_choice):
        """Тест функции создания чтения."""
        # Настраиваем мок для случайного выбора ориентации карты
        mock_random_choice.return_value = True  # Всегда возвращаем перевернутую карту

        # Создаем чтение для одной карты
        reading = create_reading(self.session, self.user, "single")
        self.assertEqual(reading.layout_type, "single")
        self.assertEqual(len(reading.cards), 1)
        self.assertTrue(reading.cards[0].is_reversed)

        # Создаем чтение для трех карт
        reading = create_reading(self.session, self.user, "three")
        self.assertEqual(reading.layout_type, "three")
        self.assertEqual(len(reading.cards), 3)
        self.assertEqual(reading.cards[0].position, "past")
        self.assertEqual(reading.cards[1].position, "present")
        self.assertEqual(reading.cards[2].position, "future")

    def test_check_daily_reading(self):
        """Тест функции проверки доступности ежедневного чтения."""
        # Пользователь без записи о ежедневном чтении
        can_read, last_reading = check_daily_reading(self.session, self.user)
        self.assertTrue(can_read)
        self.assertIsNone(last_reading)

        # Создаем запись о ежедневном чтении
        from datetime import timezone
        now = datetime.now(timezone.utc)
        daily = DailyReading(
            user_id=self.user.id,
            last_reading=now
        )
        self.session.add(daily)
        self.session.commit()

        # Проверяем, что чтение недоступно
        can_read, last_reading = check_daily_reading(self.session, self.user)
        self.assertFalse(can_read)
        self.assertEqual(last_reading, now)

    def test_update_daily_reading(self):
        """Тест функции обновления ежедневного чтения."""
        # Создаем новую запись
        update_daily_reading(self.session, self.user)

        # Проверяем, что запись создана
        daily = self.session.query(DailyReading).filter_by(user_id=self.user.id).first()
        self.assertIsNotNone(daily)

        # Получаем время последнего чтения
        old_time = daily.last_reading

        # Обновляем время (с задержкой)
        import time
        time.sleep(0.1)
        update_daily_reading(self.session, self.user)

        # Проверяем, что время обновилось
        daily = self.session.query(DailyReading).filter_by(user_id=self.user.id).first()
        self.assertGreater(daily.last_reading, old_time)

    def test_format_reading_time_until_next(self):
        """Тест функции форматирования времени до следующего чтения."""
        from datetime import timezone
        now = datetime.now(timezone.utc)

        # Тест когда нужно ждать почти 24 часа
        last_reading = now - timedelta(minutes=5)
        time_str = format_reading_time_until_next(last_reading)
        # Проверяем, что время ожидания близко к 24 часам (23-24 часа)
        hours = int(time_str.split('h')[0])
        self.assertTrue(20 <= hours <= 24, f"Expected around 23-24 hours, got {time_str}")

        # Тест когда нужно ждать 12 часов
        last_reading = now - timedelta(hours=12)
        time_str = format_reading_time_until_next(last_reading)
        # Проверяем, что время ожидания близко к 12 часам (11-13 часов)
        hours = int(time_str.split('h')[0])
        self.assertTrue(11 <= hours <= 13, f"Expected around 12 hours, got {time_str}")

if __name__ == '__main__':
    unittest.main()
