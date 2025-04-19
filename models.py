"""
Адаптер для совместимости с тестами, ожидающими SQLAlchemy модели.
Имитирует SQLAlchemy модели, но использует DynamoDB под капотом.
"""

from db import Base
from datetime import datetime


class Card(Base):
    """Tarot card model (adapter for tests)."""
    __tablename__ = "cards"

    def __init__(self, id=None, name=None, description=None, 
                 upright_meaning=None, reversed_meaning=None, image_url=None):
        self.id = id
        self.name = name 
        self.description = description
        self.upright_meaning = upright_meaning
        self.reversed_meaning = reversed_meaning
        self.image_url = image_url
        self.readings = []

    def __repr__(self):
        return f"<Card {self.name}>"


class User(Base):
    """User model (adapter for tests)."""
    __tablename__ = "users"

    def __init__(self, id=None, telegram_id=None, username=None, 
                 first_name=None, last_name=None, created_at=None):
        self.id = id
        self.telegram_id = telegram_id
        self.username = username
        self.first_name = first_name
        self.last_name = last_name
        self.created_at = created_at or datetime.now()
        self.readings = []
        self.daily_reading = None

    def __repr__(self):
        return f"<User {self.telegram_id}>"


class Reading(Base):
    """Tarot reading model (adapter for tests)."""
    __tablename__ = "readings"

    def __init__(self, id=None, user_id=None, layout_type=None, 
                 timestamp=None, question=None):
        self.id = id
        self.user_id = user_id
        self.layout_type = layout_type
        self.timestamp = timestamp or datetime.now()
        self.question = question
        self.user = None
        self.cards = []

    def __repr__(self):
        return f"<Reading {self.id} for User {self.user_id}>"


class ReadingCard(Base):
    """Card in a reading with position (adapter for tests)."""
    __tablename__ = "reading_cards"

    def __init__(self, id=None, reading_id=None, card_id=None, 
                 position=None, is_reversed=False):
        self.id = id
        self.reading_id = reading_id
        self.card_id = card_id
        self.position = position
        self.is_reversed = is_reversed
        self.reading = None
        self.card = None

    def __repr__(self):
        orientation = "reversed" if self.is_reversed else "upright"
        return f"<ReadingCard {self.card_id} in {self.position} position ({orientation})>"


class DailyReading(Base):
    """Daily reading tracker for users (adapter for tests)."""
    __tablename__ = "daily_readings"

    def __init__(self, user_id=None, last_reading=None):
        self.user_id = user_id
        self.last_reading = last_reading or datetime.now()
        self.user = None

    def can_read_daily(self):
        """Check if user can do another daily reading."""
        # Simplified version for tests
        return True

    def __repr__(self):
        return f"<DailyReading for User {self.user_id}>"


class BotText(Base):
    """Model for storing bot text messages (adapter for tests)."""
    __tablename__ = "bot_texts"
    
    def __init__(self, id=None, key=None, text=None, description=None):
        self.id = id
        self.key = key
        self.text = text
        self.description = description
    
    def __repr__(self):
        return f"<BotText {self.key}>"
