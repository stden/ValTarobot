"""
Мок-модели для тестирования, основанные на оригинальных моделях SQLAlchemy.
Этот файл создан для поддержки существующих тестов после миграции на DynamoDB.
"""
import datetime

try:
    from sqlalchemy.orm import declarative_base
    from sqlalchemy import Column, Integer, BigInteger, String, Text, Boolean, DateTime, ForeignKey, JSON
    from sqlalchemy.orm import relationship
    from sqlalchemy.sql import func

    # Создаем базовый класс для моделей
    Base = declarative_base()
except ImportError:
    # Если SQLAlchemy не установлен, создаем заглушки
    class Base:
        """Заглушка для Base."""
        pass

    class Column:
        """Заглушка для Column."""
        def __init__(self, *args, **kwargs):
            pass

    class Integer:
        """Заглушка для Integer."""
        pass

    class BigInteger:
        """Заглушка для BigInteger."""
        pass

    class String:
        """Заглушка для String."""
        def __init__(self, *args, **kwargs):
            pass

    class Text:
        """Заглушка для Text."""
        pass

    class Boolean:
        """Заглушка для Boolean."""
        pass

    class DateTime:
        """Заглушка для DateTime."""
        def __init__(self, *args, **kwargs):
            pass

    class ForeignKey:
        """Заглушка для ForeignKey."""
        def __init__(self, *args, **kwargs):
            pass

    class JSON:
        """Заглушка для JSON."""
        pass

    class relationship:
        """Заглушка для relationship."""
        def __init__(self, *args, **kwargs):
            pass

    class func:
        """Заглушка для func."""
        @staticmethod
        def now():
            return datetime.datetime.now()


class Card(Base):
    """Tarot card model."""
    __tablename__ = "cards"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False)
    description = Column(Text, nullable=False)
    upright_meaning = Column(Text, nullable=False)
    reversed_meaning = Column(Text, nullable=False)
    image_url = Column(String(255), nullable=True)

    readings = relationship("ReadingCard", back_populates="card")

    def __repr__(self):
        return f"<Card {self.name}>"


class User(Base):
    """User model."""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    telegram_id = Column(BigInteger, unique=True, nullable=False)
    username = Column(String(100), nullable=True)
    first_name = Column(String(100), nullable=True)
    last_name = Column(String(100), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    readings = relationship("Reading", back_populates="user")
    daily_reading = relationship("DailyReading", back_populates="user", uselist=False)

    def __repr__(self):
        return f"<User {self.telegram_id}>"


class Reading(Base):
    """Tarot reading model."""
    __tablename__ = "readings"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    layout_type = Column(String(50), nullable=False)  # "single", "three", "celtic"
    timestamp = Column(DateTime(timezone=True), server_default=func.now())
    question = Column(Text, nullable=True)

    user = relationship("User", back_populates="readings")
    cards = relationship("ReadingCard", back_populates="reading")

    def __repr__(self):
        return f"<Reading {self.id} for User {self.user_id}>"


class ReadingCard(Base):
    """Card in a reading with position."""
    __tablename__ = "reading_cards"

    id = Column(Integer, primary_key=True, index=True)
    reading_id = Column(Integer, ForeignKey("readings.id"), nullable=False)
    card_id = Column(Integer, ForeignKey("cards.id"), nullable=False)
    position = Column(String(50), nullable=False)  # e.g., "past", "present", "future"
    is_reversed = Column(Boolean, default=False)

    reading = relationship("Reading", back_populates="cards")
    card = relationship("Card", back_populates="readings")

    def __repr__(self):
        orientation = "reversed" if self.is_reversed else "upright"
        return f"<ReadingCard {self.card_id} in {self.position} position ({orientation})>"


class DailyReading(Base):
    """Daily reading tracker for users."""
    __tablename__ = "daily_readings"

    user_id = Column(Integer, ForeignKey("users.id"), primary_key=True)
    last_reading = Column(DateTime(timezone=True), nullable=False)

    user = relationship("User", back_populates="daily_reading")

    def can_read_daily(self):
        """Check if user can do another daily reading."""
        now = datetime.datetime.now(self.last_reading.tzinfo)
        time_since_last = now - self.last_reading
        return time_since_last.total_seconds() > 24 * 60 * 60  # 24 hours

    def __repr__(self):
        return f"<DailyReading for User {self.user_id}>"


class BotText(Base):
    """Model for storing bot text messages."""
    __tablename__ = "bot_texts"

    id = Column(Integer, primary_key=True, index=True)
    key = Column(String(100), unique=True, nullable=False)
    text = Column(Text, nullable=False)
    description = Column(Text, nullable=True)

    def __repr__(self):
        return f"<BotText {self.key}>"
