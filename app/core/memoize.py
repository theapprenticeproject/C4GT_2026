"""
Memoization utilities for sync and async functions.

Provides a unified @memoize decorator that handles both standard
and awaitable functions with optional TTL (Time To Live).
"""

from __future__ import annotations

import asyncio
import functools
import time
from collections.abc import Callable
from typing import Any, ParamSpec, TypeVar

P = ParamSpec("P")
R = TypeVar("R")


def memoize(
    ttl: int | None = None,
    maxsize: int = 128,
) -> Callable[[Callable[P, R]], Callable[P, R]]:
    """
    Unified memoization decorator for sync and async functions.

    Args:
        ttl: Time to live in seconds. If None, cache never expires.
        maxsize: Maximum number of entries in the cache.
    """

    def decorator(func: Callable[P, R]) -> Callable[P, R]:
        cache: dict[tuple[Any, ...], tuple[Any, float]] = {}

        def _get_key(*args: Any, **kwargs: Any) -> tuple[Any, ...]:
            # If the first arg looks like 'self' or 'cls', we might want to skip it 
            # or handle it specially. For simplicity in this project, we'll keep it
            # but ensure we only use hashable parts.
            filtered_args = []
            for arg in args:
                # Basic check for hashability; if not hashable, use its id or repr
                try:
                    hash(arg)
                    filtered_args.append(arg)
                except TypeError:
                    filtered_args.append(id(arg))
            
            key = tuple(filtered_args)
            if kwargs:
                key += tuple(sorted(kwargs.items()))
            return key

        if asyncio.iscoroutinefunction(func):

            @functools.wraps(func)
            async def async_wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
                key = _get_key(*args, **kwargs)
                now = time.monotonic()

                if key in cache:
                    val, expiry = cache[key]
                    if ttl is None or now < expiry:
                        return val
                    del cache[key]

                result = await func(*args, **kwargs)

                if len(cache) >= maxsize:
                    # Simple FIFO-ish eviction
                    cache.pop(next(iter(cache)))

                cache[key] = (result, now + (ttl or 0))
                return result

            return async_wrapper  # type: ignore

        else:

            @functools.wraps(func)
            def sync_wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
                key = _get_key(*args, **kwargs)
                now = time.monotonic()

                if key in cache:
                    val, expiry = cache[key]
                    if ttl is None or now < expiry:
                        return val
                    del cache[key]

                result = func(*args, **kwargs)

                if len(cache) >= maxsize:
                    cache.pop(next(iter(cache)))

                cache[key] = (result, now + (ttl or 0))
                return result

            return sync_wrapper

    return decorator
