"""
Unit tests for the user_service module.
"""
from unittest.mock import MagicMock, patch
import pytest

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
    user.display_name = "Test User"
    user.gender = "male"
    user.onboarding_completed = True
    user.created_at = "2025-01-01"
    user.last_reading_date = None
    user.save = MagicMock()
    return user


class TestRegisterUser:
    """Tests for register_user function."""

    @patch('services.user_service.UserModel')
    def test_register_new_user(self, mock_model):
        """Test registering a new user."""
        mock_model.DoesNotExist = type('DoesNotExist', (Exception,), {})
        mock_model.get.side_effect = mock_model.DoesNotExist

        result = register_user(
            telegram_id=123456789,
            username="new_user",
            first_name="New",
            last_name="User",
            gender="female"
        )

        assert result is True

    @patch('services.user_service.UserModel')
    def test_register_existing_user_updates(self, mock_model, mock_user_model):
        """Test that registering an existing user updates their info."""
        mock_model.get.return_value = mock_user_model

        result = register_user(
            telegram_id=123456789,
            username="updated_user",
            first_name="Updated"
        )

        assert result is True
        assert mock_user_model.username == "updated_user"
        assert mock_user_model.first_name == "Updated"
        mock_user_model.save.assert_called_once()

    def test_register_user_invalid_telegram_id(self):
        """Test that invalid telegram_id returns False via error handler."""
        # Error handler catches ValidationError and returns False
        result = register_user(telegram_id=0)
        assert result is False

        result = register_user(telegram_id=-1)
        assert result is False

    def test_register_user_invalid_gender(self):
        """Test that invalid gender returns False via error handler."""
        # Error handler catches ValidationError and returns False
        result = register_user(telegram_id=123456789, gender="other")
        assert result is False


class TestGetUser:
    """Tests for get_user function."""

    @patch('services.user_service.UserModel')
    def test_get_user_success(self, mock_model, mock_user_model):
        """Test getting a user successfully."""
        mock_model.get.return_value = mock_user_model

        result = get_user(123456789)

        assert result is not None
        assert result['telegram_id'] == 123456789
        assert result['username'] == "test_user"
        assert result['first_name'] == "Test"
        assert result['display_name'] == "Test User"
        assert result['gender'] == "male"

    @patch('services.user_service.UserModel')
    def test_get_user_not_found(self, mock_model):
        """Test getting a non-existent user returns None via error handler."""
        mock_model.DoesNotExist = type('DoesNotExist', (Exception,), {})
        mock_model.get.side_effect = mock_model.DoesNotExist

        # Error handler catches NotFoundError and returns None
        result = get_user(999999999)
        assert result is None


class TestUpdateUser:
    """Tests for update_user function."""

    @patch('services.user_service.UserModel')
    def test_update_user_success(self, mock_model, mock_user_model):
        """Test updating user properties successfully."""
        mock_model.get.return_value = mock_user_model

        result = update_user(123456789, username="new_username")

        assert result is True
        mock_user_model.save.assert_called_once()

    @patch('services.user_service.UserModel')
    def test_update_user_not_found(self, mock_model):
        """Test updating a non-existent user returns False via error handler."""
        mock_model.DoesNotExist = type('DoesNotExist', (Exception,), {})
        mock_model.get.side_effect = mock_model.DoesNotExist

        # Error handler catches NotFoundError and returns False
        result = update_user(999999999, username="test")
        assert result is False

    @patch('services.user_service.UserModel')
    def test_update_user_multiple_properties(self, mock_model, mock_user_model):
        """Test updating multiple user properties."""
        mock_model.get.return_value = mock_user_model

        result = update_user(
            123456789,
            username="new_username",
            first_name="New Name",
            display_name="New Display"
        )

        assert result is True
        mock_user_model.save.assert_called_once()


class TestCompleteOnboarding:
    """Tests for complete_onboarding function."""

    @patch('services.user_service.UserModel')
    def test_complete_onboarding_success(self, mock_model, mock_user_model):
        """Test completing onboarding successfully."""
        mock_user_model.onboarding_completed = False
        mock_model.get.return_value = mock_user_model

        result = complete_onboarding(123456789, "Display Name", "female")

        assert result is True
        assert mock_user_model.display_name == "Display Name"
        assert mock_user_model.gender == "female"
        assert mock_user_model.onboarding_completed is True
        mock_user_model.save.assert_called_once()

    def test_complete_onboarding_empty_display_name(self):
        """Test that empty display name returns False via error handler."""
        # Error handler catches ValidationError and returns False
        result = complete_onboarding(123456789, "", "male")
        assert result is False

    def test_complete_onboarding_invalid_gender(self):
        """Test that invalid gender returns False via error handler."""
        # Error handler catches ValidationError and returns False
        result = complete_onboarding(123456789, "Name", "other")
        assert result is False

    @patch('services.user_service.UserModel')
    def test_complete_onboarding_user_not_found(self, mock_model):
        """Test completing onboarding for non-existent user returns False."""
        mock_model.DoesNotExist = type('DoesNotExist', (Exception,), {})
        mock_model.get.side_effect = mock_model.DoesNotExist

        # Error handler catches NotFoundError and returns False
        result = complete_onboarding(999999999, "Name", "male")
        assert result is False


class TestIsOnboardingCompleted:
    """Tests for is_onboarding_completed function."""

    @patch('services.user_service.UserModel')
    def test_is_onboarding_completed_true(self, mock_model, mock_user_model):
        """Test checking onboarding status when completed."""
        mock_user_model.onboarding_completed = True
        mock_model.get.return_value = mock_user_model

        result = is_onboarding_completed(123456789)

        assert result is True

    @patch('services.user_service.UserModel')
    def test_is_onboarding_completed_false(self, mock_model, mock_user_model):
        """Test checking onboarding status when not completed."""
        mock_user_model.onboarding_completed = False
        mock_model.get.return_value = mock_user_model

        result = is_onboarding_completed(123456789)

        assert result is False

    @patch('services.user_service.UserModel')
    def test_is_onboarding_completed_user_not_found(self, mock_model):
        """Test that missing user returns False instead of raising error."""
        mock_model.DoesNotExist = type('DoesNotExist', (Exception,), {})
        mock_model.get.side_effect = mock_model.DoesNotExist

        result = is_onboarding_completed(999999999)

        assert result is False
