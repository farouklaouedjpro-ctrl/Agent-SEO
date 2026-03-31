"""Tests for error handling module."""

import pytest
import time

from src.errors import CircuitBreaker, RateLimiter, retry_on_error
from src.errors.exceptions import (
    SEOAgentError,
    NetworkError,
    RateLimitError,
    CircuitBreakerOpenError
)


class TestCircuitBreaker:
    """Test suite for CircuitBreaker."""

    @pytest.fixture
    def circuit_breaker(self):
        """Create a CircuitBreaker instance."""
        return CircuitBreaker(
            failure_threshold=3,
            reset_timeout=1,
            name="test"
        )

    def test_initial_state(self, circuit_breaker):
        """Test initial state is CLOSED."""
        assert circuit_breaker.state == "CLOSED"
        assert circuit_breaker.can_execute() is True

    def test_record_success(self, circuit_breaker):
        """Test recording success resets failure count."""
        circuit_breaker.record_failure()
        circuit_breaker.record_failure()
        circuit_breaker.record_success()

        assert circuit_breaker.failure_count == 0
        assert circuit_breaker.state == "CLOSED"

    def test_circuit_opens_after_threshold(self, circuit_breaker):
        """Test circuit opens after failure threshold."""
        circuit_breaker.record_failure()
        circuit_breaker.record_failure()
        circuit_breaker.record_failure()

        assert circuit_breaker.state == "OPEN"
        assert circuit_breaker.can_execute() is False

    def test_circuit_half_open_after_timeout(self):
        """Test circuit moves to HALF_OPEN after timeout."""
        cb = CircuitBreaker(
            failure_threshold=2,
            reset_timeout=1,
            name="test"
        )

        cb.record_failure()
        cb.record_failure()
        assert cb.state == "OPEN"

        time.sleep(1.1)

        assert cb.can_execute() is True
        assert cb.state == "HALF_OPEN"

    def test_get_retry_after(self, circuit_breaker):
        """Test getting retry after time."""
        circuit_breaker.record_failure()
        circuit_breaker.record_failure()
        circuit_breaker.record_failure()

        retry_after = circuit_breaker.get_retry_after()
        # retry_after could be 0 if enough time passed during test execution
        assert retry_after >= 0
        assert retry_after <= 1


class TestRateLimiter:
    """Test suite for RateLimiter."""

    def test_acquire_token(self):
        """Test acquiring a token."""
        limiter = RateLimiter(requests_per_minute=60, burst_size=5)

        assert limiter.acquire(timeout=1) is True

    def test_rate_limiting(self):
        """Test rate limiting behavior."""
        limiter = RateLimiter(requests_per_minute=60, burst_size=2)

        # Should succeed immediately (burst)
        assert limiter.acquire(timeout=1) is True
        assert limiter.acquire(timeout=1) is True

        # Third should wait
        start = time.time()
        result = limiter.acquire(timeout=2)
        elapsed = time.time() - start

        assert result is True
        assert elapsed >= 0.9  # Should wait ~1 second


class TestRetryDecorator:
    """Test suite for retry_on_error decorator."""

    def test_retry_success_on_first_try(self):
        """Test function succeeds on first try."""
        @retry_on_error(max_retries=3)
        def successful_func():
            return "success"

        assert successful_func() == "success"

    def test_retry_success_after_failures(self):
        """Test function succeeds after some failures."""
        call_count = 0

        @retry_on_error(max_retries=3, delay=0.01)
        def flaky_func():
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise ConnectionError("Temporary failure")
            return "success"

        result = flaky_func()
        assert result == "success"
        assert call_count == 3

    def test_retry_exhausted(self):
        """Test retry gives up after max retries."""
        @retry_on_error(max_retries=2, delay=0.01)
        def always_fails():
            raise ConnectionError("Always fails")

        with pytest.raises(ConnectionError):
            always_fails()


class TestExceptions:
    """Test suite for custom exceptions."""

    def test_seo_agent_error(self):
        """Test SEOAgentError base exception."""
        error = SEOAgentError("Test error", {"key": "value"})

        assert str(error) == "Test error"
        assert error.details == {"key": "value"}

    def test_network_error(self):
        """Test NetworkError exception."""
        error = NetworkError("Connection failed", url="https://example.com", status_code=500)

        assert "Network error" in str(error)
        assert error.details['url'] == "https://example.com"
        assert error.details['status_code'] == 500

    def test_rate_limit_error(self):
        """Test RateLimitError exception."""
        error = RateLimitError(retry_after=60)

        assert "Rate limit" in str(error)
        assert error.retry_after == 60

    def test_circuit_breaker_open_error(self):
        """Test CircuitBreakerOpenError exception."""
        error = CircuitBreakerOpenError("api", retry_after=30)

        assert "Circuit breaker" in str(error)
        assert error.service == "api"
        assert error.retry_after == 30
