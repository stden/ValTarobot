"""
Custom exceptions for the ValTarobot application.

This module defines custom exception classes that provide more context and
better error handling throughout the application. These exceptions should be
used instead of generic exceptions to provide more meaningful error messages
and to allow for more specific error handling.
"""
from typing import Optional, Dict, Any


class ValTarobotError(Exception):
    """Base exception class for all ValTarobot exceptions."""
    
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        """
        Initialize the exception.
        
        Args:
            message: A human-readable error message
            details: Additional details about the error (optional)
        """
        self.message = message
        self.details = details or {}
        super().__init__(message)


class DatabaseError(ValTarobotError):
    """Exception raised for database-related errors."""
    pass


class ValidationError(ValTarobotError):
    """Exception raised for validation errors."""
    pass


class NotFoundError(ValTarobotError):
    """Exception raised when a requested resource is not found."""
    pass


class ConfigurationError(ValTarobotError):
    """Exception raised for configuration-related errors."""
    pass


class ExternalServiceError(ValTarobotError):
    """Exception raised for errors in external services (e.g., OpenAI, Telegram)."""
    
    def __init__(self, message: str, service_name: str, details: Optional[Dict[str, Any]] = None):
        """
        Initialize the exception.
        
        Args:
            message: A human-readable error message
            service_name: The name of the external service
            details: Additional details about the error (optional)
        """
        super().__init__(message, details)
        self.service_name = service_name


class AuthenticationError(ValTarobotError):
    """Exception raised for authentication-related errors."""
    pass


class AuthorizationError(ValTarobotError):
    """Exception raised for authorization-related errors."""
    pass


class RateLimitError(ValTarobotError):
    """Exception raised when a rate limit is exceeded."""
    
    def __init__(self, message: str, retry_after: Optional[int] = None, details: Optional[Dict[str, Any]] = None):
        """
        Initialize the exception.
        
        Args:
            message: A human-readable error message
            retry_after: The number of seconds to wait before retrying (optional)
            details: Additional details about the error (optional)
        """
        super().__init__(message, details)
        self.retry_after = retry_after