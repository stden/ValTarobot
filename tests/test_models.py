"""
SQLAlchemy модели для тестов.
"""
from sqlalchemy import Column, Integer, String, create_engine
from sqlalchemy.ext.declarative import declarative_base


TestBase = declarative_base()


class TestBotText(TestBase):
    """Модель для тестов текстов бота."""
    __tablename__ = "test_bot_texts"
    
    id = Column(Integer, primary_key=True)
    key = Column(String, unique=True, nullable=False)
    text = Column(String, nullable=False)
    description = Column(String)
    
    def __repr__(self):
        return f"<TestBotText {self.key}>"
