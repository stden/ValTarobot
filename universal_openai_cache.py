"""
Universal OpenAI API caching module using Redis.
Can be used by any Python service that uses OpenAI API.
Универсальное кэширование OpenAI API через Redis для всех сервисов.
"""

import functools
import hashlib
import json
import logging
from collections.abc import Callable
from typing import Any

try:
    import redis
    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False

logger = logging.getLogger(__name__)

# Redis connection pool (shared across all services)
_redis_client = None


def get_redis_client(db: int = 4):
    """
    Get or create Redis client for OpenAI caching.

    Args:
        db: Redis database number (default: 4 for universal OpenAI cache)
    """
    global _redis_client

    if not REDIS_AVAILABLE:
        return None

    if _redis_client is None:
        try:
            _redis_client = redis.Redis(
                host='127.0.0.1',
                port=6379,
                db=db,
                decode_responses=True,
                socket_connect_timeout=2
            )
            _redis_client.ping()
            logger.info(f"✅ Redis OpenAI cache initialized (DB {db})")
        except Exception as e:
            logger.warning(f"⚠️ Redis not available: {e}. OpenAI caching disabled.")
            _redis_client = None

    return _redis_client


def get_cache_key(model: str, messages: list, **kwargs) -> str:
    """
    Generate cache key from OpenAI API parameters.

    Args:
        model: OpenAI model name
        messages: Chat messages
        **kwargs: Additional parameters (temperature, max_tokens, etc.)

    Returns:
        Cache key string
    """
    # Create deterministic representation
    cache_data = {
        "model": model,
        "messages": messages,
        **{k: v for k, v in kwargs.items() if k not in ['stream', 'timeout']}
    }

    # Sort for consistent hashing
    cache_str = json.dumps(cache_data, sort_keys=True)
    hash_key = hashlib.md5(cache_str.encode()).hexdigest()

    return f"openai:{model}:{hash_key}"


def cache_openai_response(ttl: int = 3600, db: int = 4):
    """
    Decorator to cache OpenAI API responses.

    Usage:
        @cache_openai_response(ttl=1800)
        def my_openai_call(model, messages, **kwargs):
            # Your OpenAI API call here
            return client.chat.completions.create(...)

    Args:
        ttl: Time to live in seconds (default: 1 hour)
        db: Redis database number
    """
    def decorator(func: Callable):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            client = get_redis_client(db)

            # Try to extract parameters
            model = kwargs.get('model') or (args[0] if args else None)
            messages = kwargs.get('messages') or (args[1] if len(args) > 1 else None)

            if not model or not messages:
                # Can't cache without model/messages
                return func(*args, **kwargs)

            # Try cache
            if client:
                try:
                    key = get_cache_key(model, messages, **kwargs)
                    cached = client.get(key)
                    if cached:
                        logger.info(f"✅ Cache HIT for OpenAI model={model}")
                        return json.loads(cached)
                except Exception as e:
                    logger.error(f"Redis get error: {e}")

            # Call actual function
            result = func(*args, **kwargs)

            # Save to cache
            if client and result:
                try:
                    key = get_cache_key(model, messages, **kwargs)
                    # Serialize the result
                    cache_value = json.dumps(result) if isinstance(result, (dict, list)) else str(result)
                    client.setex(key, ttl, cache_value)
                    logger.info(f"💾 Cached OpenAI response for model={model}, TTL={ttl}s")
                except Exception as e:
                    logger.error(f"Redis set error: {e}")

            return result

        return wrapper
    return decorator


def get_cached_openai_response(model: str, messages: list, db: int = 4, **kwargs) -> str | None:
    """
    Get cached OpenAI response.

    Args:
        model: OpenAI model name
        messages: Chat messages
        db: Redis database number
        **kwargs: Additional parameters

    Returns:
        Cached response or None
    """
    client = get_redis_client(db)
    if not client:
        return None

    try:
        key = get_cache_key(model, messages, **kwargs)
        cached = client.get(key)
        if cached:
            logger.info(f"✅ Cache HIT for OpenAI model={model}")
            return json.loads(cached) if cached.startswith('{') or cached.startswith('[') else cached
        logger.debug(f"❌ Cache MISS for OpenAI model={model}")
        return None
    except Exception as e:
        logger.error(f"Redis get error: {e}")
        return None


def save_openai_response(model: str, messages: list, response: Any, ttl: int = 3600, db: int = 4, **kwargs):
    """
    Save OpenAI response to cache.

    Args:
        model: OpenAI model name
        messages: Chat messages
        response: OpenAI API response
        ttl: Time to live in seconds
        db: Redis database number
        **kwargs: Additional parameters
    """
    client = get_redis_client(db)
    if not client:
        return

    try:
        key = get_cache_key(model, messages, **kwargs)
        cache_value = json.dumps(response) if isinstance(response, (dict, list)) else str(response)
        client.setex(key, ttl, cache_value)
        logger.info(f"💾 Cached OpenAI response for model={model}, TTL={ttl}s")
    except Exception as e:
        logger.error(f"Redis set error: {e}")


def clear_cache(db: int = 4) -> int:
    """Clear all OpenAI cache entries."""
    client = get_redis_client(db)
    if not client:
        return 0

    try:
        keys = list(client.scan_iter(match="openai:*"))
        if keys:
            deleted = client.delete(*keys)
            logger.info(f"🗑️ Cleared {deleted} OpenAI cache entries")
            return deleted
        return 0
    except Exception as e:
        logger.error(f"Redis clear error: {e}")
        return 0


def get_cache_stats(db: int = 4) -> dict:
    """Get cache statistics."""
    client = get_redis_client(db)
    if not client:
        return {"available": False}

    try:
        keys = list(client.scan_iter(match="openai:*"))
        info = client.info("memory")
        return {
            "available": True,
            "total_keys": len(keys),
            "memory_used": info.get("used_memory_human", "N/A"),
            "db": db
        }
    except Exception as e:
        logger.error(f"Redis stats error: {e}")
        return {"available": False, "error": str(e)}
