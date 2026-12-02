"""
Centralized error handling for the ValTarobot application.

This module provides functions for consistent error handling and logging
throughout the application. It should be used in conjunction with the
custom exception classes defined in exceptions.py.
"""
import logging
import traceback
from typing import Optional, Dict, Any, TypeVar, Callable, Type, cast

from exceptions import ValTarobotError, DatabaseError, NotFoundError

# Type variable for generic return type
T = TypeVar('T')

# Setup logging
logger = logging.getLogger(__name__)


def handle_exceptions(
    operation_name: str,
    default_value: Optional[T] = None,
    log_traceback: bool = False,
    reraise: bool = False,
    handled_exceptions: Optional[Dict[Type[Exception], Callable[[Exception], Optional[T]]]] = None
) -> Callable[[Callable[..., T]], Callable[..., Optional[T]]]:
    """
    Decorator for handling exceptions in a consistent way.
    
    Args:
        operation_name: Name of the operation being performed (for logging)
        default_value: Value to return if an exception occurs
        log_traceback: Whether to log the full traceback
        reraise: Whether to reraise the exception after handling
        handled_exceptions: Dictionary mapping exception types to handler functions
        
    Returns:
        Decorator function
    """
    def decorator(func: Callable[..., T]) -> Callable[..., Optional[T]]:
        def wrapper(*args: Any, **kwargs: Any) -> Optional[T]:
            try:
                return func(*args, **kwargs)
            except Exception as e:
                # Get context information for logging
                func_name = func.__name__
                arg_str = ", ".join([str(arg) for arg in args])
                kwarg_str = ", ".join([f"{k}={v}" for k, v in kwargs.items()])
                context = f"{func_name}({arg_str}{', ' if arg_str and kwarg_str else ''}{kwarg_str})"
                
                # Check if we have a specific handler for this exception type
                if handled_exceptions:
                    for exc_type, handler in handled_exceptions.items():
                        if isinstance(e, exc_type):
                            try:
                                return handler(e)
                            except Exception as handler_error:
                                logger.error(f"Error in exception handler for {exc_type.__name__}: {handler_error}")
                
                # Log the error with appropriate level and detail
                if isinstance(e, NotFoundError):
                    logger.warning(f"{operation_name} failed: {e.message} [context: {context}]")
                elif isinstance(e, ValTarobotError):
                    logger.error(f"{operation_name} failed: {e.message} [context: {context}]")
                    if hasattr(e, 'details') and e.details:
                        logger.error(f"Error details: {e.details}")
                else:
                    logger.error(f"{operation_name} failed with unexpected error: {str(e)} [context: {context}]")
                
                # Log traceback if requested
                if log_traceback:
                    logger.error(f"Traceback: {traceback.format_exc()}")
                
                # Reraise if requested
                if reraise:
                    raise
                
                # Return default value
                return default_value
        
        return wrapper
    
    return decorator


def log_error(error: Exception, operation_name: str, context: Optional[Dict[str, Any]] = None) -> None:
    """
    Log an error with consistent formatting.
    
    Args:
        error: The exception to log
        operation_name: Name of the operation that failed
        context: Additional context information
    """
    context_str = f" [context: {context}]" if context else ""
    
    if isinstance(error, NotFoundError):
        logger.warning(f"{operation_name} failed: {error.message}{context_str}")
    elif isinstance(error, ValTarobotError):
        logger.error(f"{operation_name} failed: {error.message}{context_str}")
        if hasattr(error, 'details') and error.details:
            logger.error(f"Error details: {error.details}")
    else:
        logger.error(f"{operation_name} failed with unexpected error: {str(error)}{context_str}")


def convert_exception(
    from_exception: Type[Exception],
    to_exception: Type[ValTarobotError],
    message: str,
    details_func: Optional[Callable[[Exception], Dict[str, Any]]] = None
) -> Callable[[Callable[..., T]], Callable[..., T]]:
    """
    Decorator to convert one exception type to another.
    
    Args:
        from_exception: The exception type to convert from
        to_exception: The exception type to convert to
        message: The message for the new exception
        details_func: Function to extract details from the original exception
        
    Returns:
        Decorator function
    """
    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        def wrapper(*args: Any, **kwargs: Any) -> T:
            try:
                return func(*args, **kwargs)
            except from_exception as e:
                details = details_func(e) if details_func else {}
                raise to_exception(message, details)
        
        return wrapper
    
    return decorator