"""
Pytest fixtures for service tests.
"""
from unittest.mock import MagicMock, patch

import pytest


@pytest.fixture
def mock_db_session():
    """Mock database session for testing."""
    session = MagicMock()
    return session


@pytest.fixture
def mock_card_model():
    """Mock CardModel for testing."""
    with patch('services.card_service.CardModel') as mock:
        yield mock


@pytest.fixture
def mock_user_model():
    """Mock UserModel for testing."""
    with patch('services.card_service.UserModel') as mock:
        yield mock


@pytest.fixture
def sample_card():
    """Sample card data for testing."""
    return {
        'id': 1,
        'name': 'The Fool',
        'description': 'The Fool represents new beginnings, faith in the future, and innocence.',
        'upright_meaning': 'Beginnings, innocence, spontaneity, a free spirit',
        'reversed_meaning': 'Holding back, recklessness, risk-taking',
        'image_url': 'https://example.com/fool.jpg'
    }
