"""Error handling module with retry and circuit breaker patterns."""

import time
import logging
from functools import wraps
from typing import Callable, Type, Tuple, Optional
from datetime import datetime, timedelta

from .exceptions import (
    SEOAgentError,
    NetworkError,
    RateLimitError,
    CircuitBreakerOpenError,
    APILimitError
)

logger = logging.getLogger(__name__)


class CircuitBreaker:
    """Circuit breaker pattern implementation."""

    def __init__(
        self,
        failure_threshold: int = 5,
        reset_timeout: int = 60,
        name: str = "default"
    ):
        self.failure_threshold = failure_threshold
        self.reset_timeout = reset_timeout
        self.name = name
        self.failure_count = 0
        self.last_failure_time: Optional[datetime] = None
        self.state = "CLOSED"  # CLOSED, OPEN, HALF_OPEN

    def record_success(self):
        """Record a successful call."""
        self.failure_count = 0
        self.state = "CLOSED"

    def record_failure(self):
        """Record a failed call."""
        self.failure_count += 1
        self.last_failure_time = datetime.now()

        if self.failure_count >= self.failure_threshold:
            self.state = "OPEN"
            logger.warning(f"Circuit breaker {self.name} opened after {self.failure_count} failures")

    def can_execute(self) -> bool:
        """Check if the circuit allows execution."""
        if self.state == "CLOSED":
            return True

        if self.state == "OPEN":
            if self.last_failure_time:
                elapsed = (datetime.now() - self.last_failure_time).total_seconds()
                if elapsed >= self.reset_timeout:
                    self.state = "HALF_OPEN"
                    logger.info(f"Circuit breaker {self.name} half-open")
                    return True
            return False

        # HALF_OPEN - allow one request
        return True

    def get_retry_after(self) -> int:
        """Get seconds until circuit might allow execution."""
        if self.state != "OPEN" or not self.last_failure_time:
            return 0
        elapsed = (datetime.now() - self.last_failure_time).total_seconds()
        return max(0, int(self.reset_timeout - elapsed))


class RateLimiter:
    """Token bucket rate limiter."""

    def __init__(self, requests_per_minute: int = 30, burst_size: int = 5):
        self.rate = requests_per_minute / 60.0  # requests per second
        self.burst_size = burst_size
        self.tokens = float(burst_size)
        self.last_update = time.time()

    def acquire(self, timeout: float = 60) -> bool:
        """Acquire a token, waiting if necessary."""
        start_time = time.time()

        while True:
            now = time.time()
            elapsed = now - self.last_update
            self.tokens = min(self.burst_size, self.tokens + elapsed * self.rate)
            self.last_update = now

            if self.tokens >= 1:
                self.tokens -= 1
                return True

            wait_time = (1 - self.tokens) / self.rate
            if time.time() - start_time + wait_time > timeout:
                return False

            time.sleep(min(wait_time, 0.1))


def retry_on_error(
    max_retries: int = 3,
    delay: float = 1.0,
    backoff_factor: float = 2.0,
    exceptions: Tuple[Type[Exception], ...] = (NetworkError, ConnectionError, TimeoutError)
):
    """Decorator for retrying failed operations with exponential backoff."""
    def decorator(func: Callable):
        @wraps(func)
        def wrapper(*args, **kwargs):
            last_exception = None
            current_delay = delay

            for attempt in range(max_retries + 1):
                try:
                    return func(*args, **kwargs)
                except exceptions as e:
                    last_exception = e
                    if attempt < max_retries:
                        logger.warning(
                            f"Attempt {attempt + 1}/{max_retries + 1} failed for {func.__name__}: {e}. "
                            f"Retrying in {current_delay}s..."
                        )
                        time.sleep(current_delay)
                        current_delay *= backoff_factor
                    else:
                        logger.error(f"All {max_retries + 1} attempts failed for {func.__name__}")

            raise last_exception

        return wrapper
    return decorator


def handle_api_errors(func: Callable):
    """Decorator to handle common API errors."""
    @wraps(func)
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except RateLimitError as e:
            logger.warning(f"Rate limit hit: {e.message}")
            if e.retry_after:
                time.sleep(e.retry_after)
            raise
        except APILimitError as e:
            logger.error(f"API limit reached: {e.message}")
            raise
        except Exception as e:
            logger.error(f"API error in {func.__name__}: {e}")
            raise
    return wrapper
