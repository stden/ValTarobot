import unittest
import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from models import Base, Card, User, Reading, ReadingCard, DailyReading, BotText
from datetime import datetime, timedelta

class TestModels(unittest.TestCase):
    """Тесты для моделей базы данных."""

    def setUp(self):
        """Создание тестовой базы данных."""
        # Используем SQLite в памяти для тестов
        self.engine = create_engine('sqlite:///:memory:')
        Base.metadata.create_all(self.engine)
        Session = sessionmaker(bind=self.engine)
        self.session = Session()

    def tearDown(self):
        """Очистка после тестов."""
        self.session.close()
        Base.metadata.drop_all(self.engine)

    def test_card_model(self):
        """Тест модели карты."""
        # Создаем тестовую карту
        card = Card(
            name="Шут",
            description="Карта символизирует начало пути",
            upright_meaning="Начало, новые возможности, спонтанность",
            reversed_meaning="Безрассудство, неосторожность, риск",
            image_url="https://example.com/fool.jpg"
        )
        self.session.add(card)
        self.session.commit()

        # Проверяем, что карта сохранилась
        saved_card = self.session.query(Card).first()
        self.assertEqual(saved_card.name, "Шут")
        self.assertEqual(saved_card.upright_meaning, "Начало, новые возможности, спонтанность")

    def test_user_model(self):
        """Тест модели пользователя."""
        # Создаем тестового пользователя
        user = User(
            telegram_id=12345,
            username="test_user",
            first_name="Тест",
            last_name="Тестович"
        )
        self.session.add(user)
        self.session.commit()

        # Проверяем, что пользователь сохранился
        saved_user = self.session.query(User).first()
        self.assertEqual(saved_user.telegram_id, 12345)
        self.assertEqual(saved_user.username, "test_user")

    def test_bot_text_model(self):
        """Тест модели текста бота."""
        # Создаем тестовый текст
        text = BotText(
            key="welcome",
            text="Добро пожаловать в Таро-бот!",
            description="Приветственное сообщение"
        )
        self.session.add(text)
        self.session.commit()

        # Проверяем, что текст сохранился
        saved_text = self.session.query(BotText).first()
        self.assertEqual(saved_text.key, "welcome")
        self.assertEqual(saved_text.text, "Добро пожаловать в Таро-бот!")

    def test_daily_reading_model(self):
        """Тест модели ежедневного чтения."""
        # Создаем пользователя
        user = User(
            telegram_id=12345,
            username="test_user"
        )
        self.session.add(user)
        self.session.commit()

        # Создаем запись о ежедневном чтении
        now = datetime.utcnow()
        daily = DailyReading(
            user_id=user.id,
            last_reading=now - timedelta(hours=25)  # День назад
        )
        self.session.add(daily)
        self.session.commit()

        # Проверяем метод can_read_daily
        self.assertTrue(daily.can_read_daily())

        # Обновляем время на текущее
        daily.last_reading = now
        self.session.commit()

        # Теперь чтение недоступно
        self.assertFalse(daily.can_read_daily())

if __name__ == '__main__':
    unittest.main()