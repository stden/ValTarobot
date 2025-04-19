"""
Вспомогательные функции для тестов.
"""
from contextlib import contextmanager
from unittest.mock import patch

from tests.test_models import TestBotText


@contextmanager
def patch_bot_text_model():
    """Контекстный менеджер для патчинга модели BotText во всех необходимых местах."""
    patches = [
        patch('models.BotText', TestBotText),
        patch('bot_texts.BotText', TestBotText),
        patch('main_web.BotText', TestBotText),
        # Добавьте другие места, где импортируется BotText
    ]
    
    for p in patches:
        p.start()
    
    try:
        yield
    finally:
        for p in patches:
            p.stop()
