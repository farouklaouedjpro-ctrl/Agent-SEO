"""Tests for cache module."""

import pytest
import tempfile
import shutil
from pathlib import Path

from src.cache import CacheManager, MemoryCache


class TestCacheManager:
    """Test suite for CacheManager."""

    @pytest.fixture
    def cache_dir(self):
        """Create a temporary cache directory."""
        temp_dir = tempfile.mkdtemp()
        yield temp_dir
        shutil.rmtree(temp_dir)

    @pytest.fixture
    def cache_manager(self, cache_dir):
        """Create a CacheManager instance."""
        return CacheManager(
            cache_dir=cache_dir,
            ttl_seconds=60,
            max_size_mb=1,
            enabled=True
        )

    def test_set_and_get(self, cache_manager):
        """Test setting and getting cache values."""
        cache_manager.set("test", "key1", {"data": "value1"})
        result = cache_manager.get("test", "key1")

        assert result == {"data": "value1"}

    def test_get_nonexistent(self, cache_manager):
        """Test getting non-existent cache value."""
        result = cache_manager.get("test", "nonexistent")

        assert result is None

    def test_ttl_expiration(self, cache_dir):
        """Test cache TTL expiration."""
        cache = CacheManager(
            cache_dir=cache_dir,
            ttl_seconds=1,  # 1 second TTL
            enabled=True
        )

        cache.set("test", "key1", "value1")
        assert cache.get("test", "key1") == "value1"

        # Wait for expiration
        import time
        time.sleep(1.5)

        assert cache.get("test", "key1") is None

    def test_clear(self, cache_manager):
        """Test clearing cache."""
        cache_manager.set("test", "key1", "value1")
        cache_manager.set("test", "key2", "value2")

        cache_manager.clear()

        assert cache_manager.get("test", "key1") is None
        assert cache_manager.get("test", "key2") is None

    def test_get_stats(self, cache_manager):
        """Test getting cache statistics."""
        cache_manager.set("test", "key1", "value1")
        cache_manager.set("test", "key2", "value2")

        stats = cache_manager.get_stats()

        assert stats['enabled'] is True
        assert stats['total_entries'] == 2
        assert stats['ttl_seconds'] == 60

    def test_disabled_cache(self, cache_dir):
        """Test disabled cache."""
        cache = CacheManager(
            cache_dir=cache_dir,
            enabled=False
        )

        cache.set("test", "key1", "value1")
        result = cache.get("test", "key1")

        assert result is None

    def test_generate_unique_keys(self, cache_manager):
        """Test that different namespaces/IDs generate unique keys."""
        cache_manager.set("ns1", "key", "value1")
        cache_manager.set("ns2", "key", "value2")

        assert cache_manager.get("ns1", "key") == "value1"
        assert cache_manager.get("ns2", "key") == "value2"


class TestMemoryCache:
    """Test suite for MemoryCache."""

    @pytest.fixture
    def memory_cache(self):
        """Create a MemoryCache instance."""
        return MemoryCache(ttl_seconds=60)

    def test_set_and_get(self, memory_cache):
        """Test setting and getting values."""
        memory_cache.set("key1", {"data": "value1"})
        result = memory_cache.get("key1")

        assert result == {"data": "value1"}

    def test_get_nonexistent(self, memory_cache):
        """Test getting non-existent value."""
        result = memory_cache.get("nonexistent")

        assert result is None

    def test_ttl_expiration(self):
        """Test TTL expiration."""
        cache = MemoryCache(ttl_seconds=1)

        cache.set("key1", "value1")
        assert cache.get("key1") == "value1"

        import time
        time.sleep(1.5)

        assert cache.get("key1") is None

    def test_clear(self, memory_cache):
        """Test clearing cache."""
        memory_cache.set("key1", "value1")
        memory_cache.set("key2", "value2")

        memory_cache.clear()

        assert len(memory_cache) == 0

    def test_len(self, memory_cache):
        """Test cache length."""
        assert len(memory_cache) == 0

        memory_cache.set("key1", "value1")
        assert len(memory_cache) == 1

        memory_cache.set("key2", "value2")
        assert len(memory_cache) == 2

    def test_overwrite_value(self, memory_cache):
        """Test overwriting existing value."""
        memory_cache.set("key1", "value1")
        memory_cache.set("key1", "value2")

        assert memory_cache.get("key1") == "value2"
        assert len(memory_cache) == 1
