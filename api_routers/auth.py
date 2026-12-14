"""
Authentication utilities for the API.
This module provides functions for API key and admin authentication.
"""
import logging
import os

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBasic, HTTPBasicCredentials, APIKeyHeader

# Setup logging
logger = logging.getLogger(__name__)

# Security schemes
security = HTTPBasic()
api_key_header = APIKeyHeader(name="X-API-Key")

# Secrets from environment or defaults for development
SECRET_API_KEY = os.environ.get("API_KEY", "dev_api_key")
ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "admin")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "admin")

def verify_api_key(api_key: str = Depends(api_key_header)):
    """
    Verify that the API key is valid.
    
    Args:
        api_key: The API key from the X-API-Key header
        
    Returns:
        bool: True if the API key is valid
        
    Raises:
        HTTPException: If the API key is invalid
    """
    if api_key != SECRET_API_KEY:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверный API ключ",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return True

def verify_admin(credentials: HTTPBasicCredentials = Depends(security)):
    """
    Verify that the user has admin credentials.
    
    Args:
        credentials: The HTTP basic auth credentials
        
    Returns:
        bool: True if the credentials are valid
        
    Raises:
        HTTPException: If the credentials are invalid
    """
    correct_username = credentials.username == ADMIN_USERNAME
    correct_password = credentials.password == ADMIN_PASSWORD

    if not (correct_username and correct_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверные учетные данные",
            headers={"WWW-Authenticate": "Basic"},
        )
    return True