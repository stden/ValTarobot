"""
SQLAlchemy models for PostgreSQL database.
"""

from datetime import datetime
from typing import Optional

from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, ForeignKey, Float, JSON, UniqueConstraint
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship

Base = declarative_base()


class User(Base):
    """User model for storing Telegram users."""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    telegram_id = Column(Integer, unique=True, nullable=False, index=True)
    username = Column(String(255), nullable=True)
    first_name = Column(String(255), nullable=True)
    last_name = Column(String(255), nullable=True)
    display_name = Column(String(255), nullable=True)
    gender = Column(String(50), nullable=True)
    language_code = Column(String(10), nullable=True)
    is_active = Column(Boolean, default=True)
    is_premium = Column(Boolean, default=False)
    premium_until = Column(DateTime, nullable=True)
    onboarding_completed = Column(Boolean, default=False)
    daily_readings = Column(Integer, default=0)
    total_readings = Column(Integer, default=0)
    last_daily_reading = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    readings = relationship("Reading", back_populates="user", cascade="all, delete-orphan")
    messages = relationship("UserMessage", back_populates="user", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<User(telegram_id={self.telegram_id}, username='{self.username}')>"
    
    @property
    def can_read_daily(self) -> bool:
        """Check if user can perform daily reading."""
        if not self.last_daily_reading:
            return True
        return (datetime.utcnow() - self.last_daily_reading).days >= 1


class Card(Base):
    """Tarot card model."""
    __tablename__ = "cards"

    id = Column(Integer, primary_key=True, autoincrement=True)
    card_id = Column(String(50), unique=True, nullable=False, index=True)
    name = Column(String(255), nullable=False)
    arcana = Column(String(50), nullable=False)
    number = Column(Integer, nullable=True)
    suit = Column(String(50), nullable=True)
    element = Column(String(50), nullable=True)
    keywords = Column(JSON, nullable=True)
    description = Column(Text, nullable=True)
    upright_meaning = Column(Text, nullable=True)
    reversed_meaning = Column(Text, nullable=True)
    love_upright = Column(Text, nullable=True)
    love_reversed = Column(Text, nullable=True)
    career_upright = Column(Text, nullable=True)
    career_reversed = Column(Text, nullable=True)
    health_upright = Column(Text, nullable=True)
    health_reversed = Column(Text, nullable=True)
    spirituality_upright = Column(Text, nullable=True)
    spirituality_reversed = Column(Text, nullable=True)
    image_url = Column(String(500), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    reading_cards = relationship("ReadingCard", back_populates="card")
    
    def __repr__(self):
        return f"<Card(card_id='{self.card_id}', name='{self.name}')>"


class Reading(Base):
    """Tarot reading model."""
    __tablename__ = "readings"

    id = Column(Integer, primary_key=True, autoincrement=True)
    reading_id = Column(String(100), unique=True, nullable=False, index=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    layout_type = Column(String(50), nullable=False)
    question = Column(Text, nullable=True)
    interpretation = Column(Text, nullable=True)
    is_daily = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="readings")
    cards = relationship("ReadingCard", back_populates="reading", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Reading(reading_id='{self.reading_id}', layout_type='{self.layout_type}')>"


class ReadingCard(Base):
    """Association table for cards in readings with positions."""
    __tablename__ = "reading_cards"

    id = Column(Integer, primary_key=True, autoincrement=True)
    reading_id = Column(String(100), ForeignKey('readings.reading_id'), nullable=False)
    card_id = Column(String(50), ForeignKey('cards.card_id'), nullable=False)
    position = Column(String(100), nullable=False)
    position_order = Column(Integer, nullable=False)
    is_reversed = Column(Boolean, default=False)
    interpretation = Column(Text, nullable=True)
    
    # Relationships
    reading = relationship("Reading", back_populates="cards")
    card = relationship("Card", back_populates="reading_cards")
    
    __table_args__ = (
        UniqueConstraint('reading_id', 'position', name='_reading_position_uc'),
    )
    
    def __repr__(self):
        orientation = "reversed" if self.is_reversed else "upright"
        return f"<ReadingCard(card='{self.card_id}', position='{self.position}', {orientation})>"


class BotText(Base):
    """Bot text messages for multilingual support."""
    __tablename__ = "bot_texts"

    id = Column(Integer, primary_key=True, autoincrement=True)
    key = Column(String(255), unique=True, nullable=False, index=True)
    text = Column(Text, nullable=False)
    description = Column(Text, nullable=True)
    language = Column(String(10), default='ru')
    category = Column(String(100), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f"<BotText(key='{self.key}', language='{self.language}')>"


class Button(Base):
    """Dynamic button configurations."""
    __tablename__ = "buttons"

    id = Column(Integer, primary_key=True, autoincrement=True)
    key = Column(String(255), unique=True, nullable=False, index=True)
    text = Column(String(255), nullable=False)
    callback_data = Column(String(255), nullable=True)
    url = Column(String(500), nullable=True)
    is_visible = Column(Boolean, default=True)
    order = Column(Integer, default=0)
    parent_menu = Column(String(100), nullable=True)
    required_premium = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f"<Button(key='{self.key}', text='{self.text}')>"


class OpenAIPrompt(Base):
    """OpenAI prompt templates."""
    __tablename__ = "openai_prompts"

    id = Column(Integer, primary_key=True, autoincrement=True)
    key = Column(String(255), unique=True, nullable=False, index=True)
    prompt = Column(Text, nullable=False)
    model = Column(String(50), default='gpt-4')
    temperature = Column(Float, default=0.7)
    max_tokens = Column(Integer, default=500)
    description = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f"<OpenAIPrompt(key='{self.key}', model='{self.model}')>"


class UserMessage(Base):
    """User messages for analytics and history."""
    __tablename__ = "user_messages"

    id = Column(Integer, primary_key=True, autoincrement=True)
    message_id = Column(String(100), unique=True, nullable=False, index=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    message_text = Column(Text, nullable=True)
    message_type = Column(String(50), nullable=False)
    command = Column(String(100), nullable=True)
    callback_data = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="messages")
    
    def __repr__(self):
        return f"<UserMessage(message_id='{self.message_id}', type='{self.message_type}')>"