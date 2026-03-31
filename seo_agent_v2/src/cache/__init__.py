"""Cache module for storing and retrieving cached analyses."""

import os
import json
import time
import hashlib
import logging
from typing import Any, Optional, Dict
from pathlib import Path
from datetime import datetime, timedelta

from ..errors.exceptions import CacheError

logger = logging.getLogger(__name__)


class CacheManager:
    """Manages caching of analysis results."""

    def __init__(
        self,
        cache_dir: str = ".cache",
        ttl_seconds: int = 3600,
        max_size_mb: int = 100,
        enabled: bool = True
    ):
        self.cache_dir = Path(cache_dir)
        self.ttl_seconds = ttl_seconds
        self.max_size_bytes = max_size_mb * 1024 * 1024
        self.enabled = enabled

        if enabled:
            self._ensure_cache_dir()

    def _ensure_cache_dir(self):
        """Create cache directory if it doesn't exist."""
        try:
            self.cache_dir.mkdir(parents=True, exist_ok=True)
        except OSError as e:
            raise CacheError(f"Failed to create cache directory: {e}")

    def _generate_key(self, namespace: str, identifier: str) -> str:
        """Generate a unique cache key."""
        content = f"{namespace}:{identifier}"
        return hashlib.md5(content.encode()).hexdigest()

    def _get_cache_path(self, key: str) -> Path:
        """Get the file path for a cache key."""
        return self.cache_dir / f"{key}.json"

    def _is_expired(self, timestamp: float) -> bool:
        """Check if a cache entry is expired."""
        return time.time() - timestamp > self.ttl_seconds

    def get(self, namespace: str, identifier: str) -> Optional[Any]:
        """Retrieve an item from cache."""
        if not self.enabled:
            return None

        key = self._generate_key(namespace, identifier)
        cache_path = self._get_cache_path(key)

        try:
            if not cache_path.exists():
                return None

            with open(cache_path, 'r', encoding='utf-8') as f:
                data = json.load(f)

            if self._is_expired(data.get('timestamp', 0)):
                self._remove(key)
                return None

            logger.debug(f"Cache hit: {namespace}/{identifier}")
            return data.get('value')

        except (json.JSONDecodeError, OSError) as e:
            logger.warning(f"Cache read error: {e}")
            return None

    def set(self, namespace: str, identifier: str, value: Any) -> bool:
        """Store an item in cache."""
        if not self.enabled:
            return False

        key = self._generate_key(namespace, identifier)
        cache_path = self._get_cache_path(key)

        try:
            # Check cache size before adding
            self._cleanup_if_needed()

            data = {
                'timestamp': time.time(),
                'namespace': namespace,
                'identifier': identifier,
                'value': value
            }

            with open(cache_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)

            logger.debug(f"Cached: {namespace}/{identifier}")
            return True

        except (OSError, TypeError) as e:
            logger.warning(f"Cache write error: {e}")
            return False

    def _remove(self, key: str):
        """Remove a specific cache entry."""
        cache_path = self._get_cache_path(key)
        try:
            if cache_path.exists():
                cache_path.unlink()
        except OSError as e:
            logger.warning(f"Cache delete error: {e}")

    def _get_cache_size(self) -> int:
        """Get total size of cache directory."""
        total = 0
        for file in self.cache_dir.glob("*.json"):
            total += file.stat().st_size
        return total

    def _cleanup_if_needed(self):
        """Clean up old cache entries if size limit exceeded."""
        current_size = self._get_cache_size()

        if current_size < self.max_size_bytes:
            return

        logger.info("Cache size limit reached, cleaning up...")

        # Get all cache files with their timestamps
        files = []
        for file in self.cache_dir.glob("*.json"):
            try:
                with open(file, 'r') as f:
                    data = json.load(f)
                files.append((file, data.get('timestamp', 0)))
            except (json.JSONDecodeError, OSError):
                files.append((file, 0))

        # Sort by timestamp (oldest first)
        files.sort(key=lambda x: x[1])

        # Remove oldest files until under limit
        for file, _ in files:
            try:
                file.unlink()
                current_size -= file.stat().st_size
            except OSError:
                pass

            if current_size < self.max_size_bytes * 0.8:  # 80% of max
                break

    def clear(self):
        """Clear all cache entries."""
        try:
            for file in self.cache_dir.glob("*.json"):
                file.unlink()
            logger.info("Cache cleared")
        except OSError as e:
            raise CacheError(f"Failed to clear cache: {e}")

    def get_stats(self) -> Dict:
        """Get cache statistics."""
        if not self.enabled:
            return {"enabled": False}

        files = list(self.cache_dir.glob("*.json"))
        total_size = sum(f.stat().st_size for f in files)

        expired_count = 0
        for file in files:
            try:
                with open(file, 'r') as f:
                    data = json.load(f)
                if self._is_expired(data.get('timestamp', 0)):
                    expired_count += 1
            except (json.JSONDecodeError, OSError):
                pass

        return {
            "enabled": True,
            "total_entries": len(files),
            "expired_entries": expired_count,
            "total_size_mb": round(total_size / (1024 * 1024), 2),
            "max_size_mb": self.max_size_bytes / (1024 * 1024),
            "ttl_seconds": self.ttl_seconds
        }


class MemoryCache:
    """Simple in-memory cache for short-term caching."""

    def __init__(self, ttl_seconds: int = 300):
        self.ttl_seconds = ttl_seconds
        self._cache: Dict[str, Dict] = {}

    def get(self, key: str) -> Optional[Any]:
        """Get item from memory cache."""
        if key not in self._cache:
            return None

        entry = self._cache[key]
        if time.time() - entry['timestamp'] > self.ttl_seconds:
            del self._cache[key]
            return None

        return entry['value']

    def set(self, key: str, value: Any):
        """Set item in memory cache."""
        self._cache[key] = {
            'timestamp': time.time(),
            'value': value
        }

    def clear(self):
        """Clear memory cache."""
        self._cache.clear()

    def __len__(self):
        return len(self._cache)
