"""
Unit tests for the user_service module.
"""
import pytest
from unittest.mock import patch, MagicMock

from services.user_service import (
    register_user,
    get_user,
    update_user,
    complete_onboarding,
    is_onboarding_completed
)

@pytest.fixture
def mock_user_model():
    """Create a mock UserModel for testing."""
    user = MagicMock()
    user.telegram_id = 123456789
    user.username = "test_user"
    user.first_name = "Test"
    user.last_name = "User"
    user.display_name = None
    user.gender = None
    user.created_at = "2023-01-01T12:00:00"
    user.last_reading_date = None
    user.onboarding_completed = False
    return user

def test_register_user_new():
    """Test registering a new user."""
    # Mock the UserModel.get method to raise DoesNotExist
    with patch('services.user_service.UserModel.get') as mock_get:
        mock_get.side_effect = MagicMock(side_effect=Exception("DoesNotExist"))
        
        # Mock the UserModel constructor and save method
        with patch('services.user_service.UserModel') as mock_user_class:
            # Set up the mock to return a user object
            mock_user = MagicMock()
            mock_user_class.return_value = mock_user
            
            # Call the function
            result = register_user(
                telegram_id=123456789,
                username="test_user",
                first_name="Test",
                last_name="User"
            )
            
            # Check that the mocks were called with the correct arguments
            mock_get.assert_called_once_with(123456789)
            mock_user_class.assert_called_once_with(
                telegram_id=123456789,
                username="test_user",
                first_name="Test",
                last_name="User",
                display_name=None,
                gender=None
            )
            mock_user.save.assert_called_once()
            
            # Check the returned value
            assert result is True

def test_register_user_existing(mock_user_model):
    """Test updating an existing user."""
    # Mock the UserModel.get method
    with patch('services.user_service.UserModel.get') as mock_get:
        # Set up the mock to return a user object
        mock_get.return_value = mock_user_model
        
        # Call the function
        result = register_user(
            telegram_id=123456789,
            username="new_username",
            first_name="New",
            last_name="Name",
            display_name="Display Name",
            gender="male"
        )
        
        # Check that the mock was called with the correct arguments
        mock_get.assert_called_once_with(123456789)
        
        # Check that the user properties were updated
        assert mock_user_model.username == "new_username"
        assert mock_user_model.first_name == "New"
        assert mock_user_model.last_name == "Name"
        assert mock_user_model.display_name == "Display Name"
        assert mock_user_model.gender == "male"
        assert mock_user_model.save.called
        
        # Check the returned value
        assert result is True

def test_register_user_error():
    """Test registering a user when an error occurs."""
    # Mock the UserModel.get method to raise an exception
    with patch('services.user_service.UserModel.get') as mock_get:
        mock_get.side_effect = Exception("Database error")
        
        # Call the function
        result = register_user(
            telegram_id=123456789,
            username="test_user",
            first_name="Test",
            last_name="User"
        )
        
        # Check that the mock was called with the correct arguments
        mock_get.assert_called_once_with(123456789)
        
        # Check the returned value
        assert result is False

def test_get_user(mock_user_model):
    """Test getting a user."""
    # Mock the UserModel.get method
    with patch('services.user_service.UserModel.get') as mock_get:
        # Set up the mock to return a user object
        mock_get.return_value = mock_user_model
        
        # Call the function
        result = get_user(123456789)
        
        # Check that the mock was called with the correct arguments
        mock_get.assert_called_once_with(123456789)
        
        # Check the returned value
        assert result['telegram_id'] == 123456789
        assert result['username'] == "test_user"
        assert result['first_name'] == "Test"
        assert result['last_name'] == "User"
        assert result['display_name'] is None
        assert result['gender'] is None
        assert result['created_at'] == "2023-01-01T12:00:00"
        assert result['last_reading_date'] is None
        assert result['onboarding_completed'] is False

def test_get_user_not_found():
    """Test getting a user that doesn't exist."""
    # Mock the UserModel.get method to raise DoesNotExist
    with patch('services.user_service.UserModel.get') as mock_get:
        mock_get.side_effect = MagicMock(side_effect=Exception("DoesNotExist"))
        
        # Call the function
        result = get_user(123456789)
        
        # Check that the mock was called with the correct arguments
        mock_get.assert_called_once_with(123456789)
        
        # Check the returned value
        assert result is None

def test_get_user_error():
    """Test getting a user when an error occurs."""
    # Mock the UserModel.get method to raise an exception
    with patch('services.user_service.UserModel.get') as mock_get:
        mock_get.side_effect = Exception("Database error")
        
        # Call the function
        result = get_user(123456789)
        
        # Check that the mock was called with the correct arguments
        mock_get.assert_called_once_with(123456789)
        
        # Check the returned value
        assert result is None

def test_update_user(mock_user_model):
    """Test updating a user."""
    # Mock the UserModel.get method
    with patch('services.user_service.UserModel.get') as mock_get:
        # Set up the mock to return a user object
        mock_get.return_value = mock_user_model
        
        # Call the function
        result = update_user(
            telegram_id=123456789,
            display_name="Display Name",
            gender="male",
            onboarding_completed=True
        )
        
        # Check that the mock was called with the correct arguments
        mock_get.assert_called_once_with(123456789)
        
        # Check that the user properties were updated
        assert mock_user_model.display_name == "Display Name"
        assert mock_user_model.gender == "male"
        assert mock_user_model.onboarding_completed is True
        assert mock_user_model.save.called
        
        # Check the returned value
        assert result is True

def test_update_user_not_found():
    """Test updating a user that doesn't exist."""
    # Mock the UserModel.get method to raise DoesNotExist
    with patch('services.user_service.UserModel.get') as mock_get:
        mock_get.side_effect = MagicMock(side_effect=Exception("DoesNotExist"))
        
        # Call the function
        result = update_user(
            telegram_id=123456789,
            display_name="Display Name"
        )
        
        # Check that the mock was called with the correct arguments
        mock_get.assert_called_once_with(123456789)
        
        # Check the returned value
        assert result is False

def test_update_user_error():
    """Test updating a user when an error occurs."""
    # Mock the UserModel.get method to raise an exception
    with patch('services.user_service.UserModel.get') as mock_get:
        mock_get.side_effect = Exception("Database error")
        
        # Call the function
        result = update_user(
            telegram_id=123456789,
            display_name="Display Name"
        )
        
        # Check that the mock was called with the correct arguments
        mock_get.assert_called_once_with(123456789)
        
        # Check the returned value
        assert result is False

def test_complete_onboarding(mock_user_model):
    """Test completing the onboarding process."""
    # Mock the UserModel.get method
    with patch('services.user_service.UserModel.get') as mock_get:
        # Set up the mock to return a user object
        mock_get.return_value = mock_user_model
        
        # Call the function
        result = complete_onboarding(
            telegram_id=123456789,
            display_name="Display Name",
            gender="male"
        )
        
        # Check that the mock was called with the correct arguments
        mock_get.assert_called_once_with(123456789)
        
        # Check that the user properties were updated
        assert mock_user_model.display_name == "Display Name"
        assert mock_user_model.gender == "male"
        assert mock_user_model.onboarding_completed is True
        assert mock_user_model.save.called
        
        # Check the returned value
        assert result is True

def test_complete_onboarding_not_found():
    """Test completing the onboarding process for a user that doesn't exist."""
    # Mock the UserModel.get method to raise DoesNotExist
    with patch('services.user_service.UserModel.get') as mock_get:
        mock_get.side_effect = MagicMock(side_effect=Exception("DoesNotExist"))
        
        # Call the function
        result = complete_onboarding(
            telegram_id=123456789,
            display_name="Display Name",
            gender="male"
        )
        
        # Check that the mock was called with the correct arguments
        mock_get.assert_called_once_with(123456789)
        
        # Check the returned value
        assert result is False

def test_complete_onboarding_error():
    """Test completing the onboarding process when an error occurs."""
    # Mock the UserModel.get method to raise an exception
    with patch('services.user_service.UserModel.get') as mock_get:
        mock_get.side_effect = Exception("Database error")
        
        # Call the function
        result = complete_onboarding(
            telegram_id=123456789,
            display_name="Display Name",
            gender="male"
        )
        
        # Check that the mock was called with the correct arguments
        mock_get.assert_called_once_with(123456789)
        
        # Check the returned value
        assert result is False

def test_is_onboarding_completed(mock_user_model):
    """Test checking if onboarding is completed."""
    # Set up the mock user
    mock_user_model.onboarding_completed = True
    
    # Mock the UserModel.get method
    with patch('services.user_service.UserModel.get') as mock_get:
        # Set up the mock to return a user object
        mock_get.return_value = mock_user_model
        
        # Call the function
        result = is_onboarding_completed(123456789)
        
        # Check that the mock was called with the correct arguments
        mock_get.assert_called_once_with(123456789)
        
        # Check the returned value
        assert result is True

def test_is_onboarding_completed_not_found():
    """Test checking if onboarding is completed for a user that doesn't exist."""
    # Mock the UserModel.get method to raise DoesNotExist
    with patch('services.user_service.UserModel.get') as mock_get:
        mock_get.side_effect = MagicMock(side_effect=Exception("DoesNotExist"))
        
        # Call the function
        result = is_onboarding_completed(123456789)
        
        # Check that the mock was called with the correct arguments
        mock_get.assert_called_once_with(123456789)
        
        # Check the returned value
        assert result is False

def test_is_onboarding_completed_error():
    """Test checking if onboarding is completed when an error occurs."""
    # Mock the UserModel.get method to raise an exception
    with patch('services.user_service.UserModel.get') as mock_get:
        mock_get.side_effect = Exception("Database error")
        
        # Call the function
        result = is_onboarding_completed(123456789)
        
        # Check that the mock was called with the correct arguments
        mock_get.assert_called_once_with(123456789)
        
        # Check the returned value
        assert result is False