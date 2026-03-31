"""Custom exceptions for SEO Agent."""

from typing import Optional


class SEOAgentError(Exception):
    """Base exception for SEO Agent."""

    def __init__(self, message: str, details: Optional[dict] = None):
        self.message = message
        self.details = details or {}
        super().__init__(self.message)


class NetworkError(SEOAgentError):
    """Raised when network operations fail."""

    def __init__(self, message: str, url: Optional[str] = None, status_code: Optional[int] = None):
        details = {"url": url, "status_code": status_code}
        super().__init__(f"Network error: {message}", details)


class RateLimitError(SEOAgentError):
    """Raised when rate limit is exceeded."""

    def __init__(self, retry_after: Optional[int] = None):
        self.retry_after = retry_after
        message = "Rate limit exceeded"
        if retry_after:
            message += f". Retry after {retry_after} seconds"
        super().__init__(message, {"retry_after": retry_after})


class CacheError(SEOAgentError):
    """Raised when cache operations fail."""

    pass


class ConfigurationError(SEOAgentError):
    """Raised when configuration is invalid."""

    pass


class APILimitError(SEOAgentError):
    """Raised when API quota is exhausted."""

    def __init__(self, api_name: str, reset_time: Optional[str] = None):
        self.api_name = api_name
        self.reset_time = reset_time
        message = f"{api_name} API limit reached"
        if reset_time:
            message += f". Resets at {reset_time}"
        super().__init__(message)


class CircuitBreakerOpenError(SEOAgentError):
    """Raised when circuit breaker is open."""

    def __init__(self, service: str, retry_after: int):
        self.service = service
        self.retry_after = retry_after
        super().__init__(
            f"Circuit breaker open for {service}. Retry after {retry_after} seconds",
            {"service": service, "retry_after": retry_after}
        )


class ValidationError(SEOAgentError):
    """Raised when input validation fails."""

    pass


class ParsingError(SEOAgentError):
    """Raised when parsing HTML/content fails."""

    def __init__(self, message: str, url: Optional[str] = None):
        details = {"url": url}
        super().__init__(f"Parsing error: {message}", details)
