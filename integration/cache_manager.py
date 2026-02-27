"""
Simulation Result Cache Manager
==============================

Caches simulation results to improve performance and reduce redundant computations.

Features:
- Hash-based cache keys from configuration + operating parameters
- LRU cache with configurable size limits
- Automatic cache invalidation
- Memory-efficient storage
- Cache statistics and management

Usage:
    from integration.cache_manager import cache_simulation_result, get_cached_result

    # Try to get cached result first
    result = get_cached_result(config_dict, Po_mbar=200, Qw_mlhr=5)
    if result is None:
        # Run simulation and cache result
        result = run_simulation(config_dict, Po_mbar=200, Qw_mlhr=5)
        cache_simulation_result(config_dict, Po_mbar=200, Qw_mlhr=5, result=result)
"""

import logging
import hashlib
import json
import time
from typing import Dict, Any, Optional, List, Tuple
from dataclasses import dataclass, asdict
from collections import OrderedDict
import threading

logger = logging.getLogger(__name__)


@dataclass
class CacheEntry:
    """Cache entry with metadata."""
    data: Dict[str, Any]
    timestamp: float
    access_count: int
    computation_time: Optional[float] = None


class LRUCache:
    """Thread-safe LRU cache implementation."""

    def __init__(self, max_size: int = 100):
        self.max_size = max_size
        self.cache: OrderedDict[str, CacheEntry] = OrderedDict()
        self._lock = threading.RLock()
        self.stats = {
            'hits': 0,
            'misses': 0,
            'evictions': 0,
            'total_requests': 0
        }

    def get(self, key: str) -> Optional[CacheEntry]:
        """Get item from cache."""
        with self._lock:
            self.stats['total_requests'] += 1

            if key in self.cache:
                # Move to end (most recently used)
                entry = self.cache.pop(key)
                self.cache[key] = entry
                entry.access_count += 1
                self.stats['hits'] += 1

                logger.debug(f"Cache HIT for key: {key[:16]}... (access count: {entry.access_count})")
                return entry
            else:
                self.stats['misses'] += 1
                logger.debug(f"Cache MISS for key: {key[:16]}...")
                return None

    def put(self, key: str, entry: CacheEntry) -> None:
        """Add item to cache."""
        with self._lock:
            if key in self.cache:
                # Update existing entry
                self.cache.pop(key)
                self.cache[key] = entry
                logger.debug(f"Cache UPDATE for key: {key[:16]}...")
            else:
                # Add new entry
                if len(self.cache) >= self.max_size:
                    # Remove least recently used
                    oldest_key = next(iter(self.cache))
                    self.cache.pop(oldest_key)
                    self.stats['evictions'] += 1
                    logger.debug(f"Cache EVICTION: {oldest_key[:16]}...")

                self.cache[key] = entry
                logger.debug(f"Cache ADD for key: {key[:16]}...")

    def clear(self) -> None:
        """Clear all cache entries."""
        with self._lock:
            cleared_count = len(self.cache)
            self.cache.clear()
            logger.info(f"Cache cleared: {cleared_count} entries removed")

    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        with self._lock:
            total_requests = self.stats['total_requests']
            hit_rate = (self.stats['hits'] / total_requests * 100) if total_requests > 0 else 0

            return {
                'size': len(self.cache),
                'max_size': self.max_size,
                'hit_rate_percent': hit_rate,
                'total_requests': total_requests,
                'hits': self.stats['hits'],
                'misses': self.stats['misses'],
                'evictions': self.stats['evictions']
            }

    def get_entries_by_age(self) -> List[Tuple[str, float, int]]:
        """Get cache entries sorted by age (newest first)."""
        with self._lock:
            entries = []
            for key, entry in self.cache.items():
                age_seconds = time.time() - entry.timestamp
                entries.append((key[:16] + "...", age_seconds, entry.access_count))
            return sorted(entries, key=lambda x: x[1])  # Sort by age


# Global cache instance
_simulation_cache = LRUCache(max_size=100)


def _generate_cache_key(config: Dict[str, Any], **kwargs) -> str:
    """
    Generate a stable hash key from configuration and parameters.

    Args:
        config: Configuration dictionary
        **kwargs: Additional parameters (Po_mbar, Qw_mlhr, etc.)

    Returns:
        SHA-256 hash string
    """
    # Create a stable representation of the config
    # Sort keys to ensure consistent hashing
    def sort_dict_recursively(d):
        if isinstance(d, dict):
            return {k: sort_dict_recursively(v) for k, v in sorted(d.items())}
        elif isinstance(d, list):
            return [sort_dict_recursively(item) for item in d]
        else:
            return d

    # Combine config with additional parameters
    cache_data = {
        'config': sort_dict_recursively(config),
        'parameters': {k: v for k, v in sorted(kwargs.items())}
    }

    # Generate JSON representation and hash
    json_str = json.dumps(cache_data, sort_keys=True, separators=(',', ':'))
    hash_obj = hashlib.sha256(json_str.encode('utf-8'))
    return hash_obj.hexdigest()


def cache_simulation_result(config: Dict[str, Any], result: Dict[str, Any],
                          computation_time: Optional[float] = None, **kwargs) -> None:
    """
    Cache a simulation result.

    Args:
        config: Configuration dictionary
        result: Simulation result data
        computation_time: Time taken to compute result
        **kwargs: Additional parameters that identify this simulation
    """
    try:
        cache_key = _generate_cache_key(config, **kwargs)

        entry = CacheEntry(
            data=result.copy(),  # Deep copy to avoid mutations
            timestamp=time.time(),
            access_count=0,
            computation_time=computation_time
        )

        _simulation_cache.put(cache_key, entry)

        logger.info(f"Cached simulation result: {cache_key[:16]}... "
                   f"(computation_time: {computation_time:.3f}s)" if computation_time else "")

    except Exception as e:
        logger.warning(f"Failed to cache simulation result: {e}")


def get_cached_result(config: Dict[str, Any], **kwargs) -> Optional[Dict[str, Any]]:
    """
    Get cached simulation result.

    Args:
        config: Configuration dictionary
        **kwargs: Additional parameters that identify this simulation

    Returns:
        Cached result data, or None if not found
    """
    try:
        cache_key = _generate_cache_key(config, **kwargs)
        entry = _simulation_cache.get(cache_key)

        if entry is not None:
            logger.info(f"Retrieved cached result: {cache_key[:16]}... "
                       f"(age: {time.time() - entry.timestamp:.1f}s, "
                       f"accesses: {entry.access_count})")
            return entry.data.copy()  # Return copy to avoid mutations
        else:
            return None

    except Exception as e:
        logger.warning(f"Failed to retrieve cached result: {e}")
        return None


def clear_cache() -> None:
    """Clear all cached results."""
    _simulation_cache.clear()


def get_cache_stats() -> Dict[str, Any]:
    """Get cache statistics."""
    return _simulation_cache.get_stats()


def get_cache_entries() -> List[Tuple[str, float, int]]:
    """Get list of cache entries with age and access count."""
    return _simulation_cache.get_entries_by_age()


def set_cache_size(max_size: int) -> None:
    """Set maximum cache size."""
    global _simulation_cache
    old_size = _simulation_cache.max_size
    _simulation_cache.max_size = max_size

    # If new size is smaller, trim cache
    if max_size < old_size:
        with _simulation_cache._lock:
            while len(_simulation_cache.cache) > max_size:
                oldest_key = next(iter(_simulation_cache.cache))
                _simulation_cache.cache.pop(oldest_key)
                _simulation_cache.stats['evictions'] += 1

    logger.info(f"Cache size changed: {old_size} → {max_size}")


def is_cache_effective() -> bool:
    """Check if cache is providing benefits."""
    stats = get_cache_stats()
    total_requests = stats['total_requests']

    if total_requests < 10:
        return False  # Too few requests to judge

    hit_rate = stats['hit_rate_percent']
    return hit_rate > 10  # Consider effective if >10% hit rate


class CacheContextManager:
    """Context manager for temporary cache settings."""

    def __init__(self, max_size: Optional[int] = None, clear_on_enter: bool = False):
        self.max_size = max_size
        self.clear_on_enter = clear_on_enter
        self.original_size = None

    def __enter__(self):
        if self.clear_on_enter:
            clear_cache()

        if self.max_size is not None:
            self.original_size = _simulation_cache.max_size
            set_cache_size(self.max_size)

        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.original_size is not None:
            set_cache_size(self.original_size)


# Context managers for different use cases
def with_cache_disabled():
    """Context manager that disables caching temporarily."""
    return CacheContextManager(max_size=0)


def with_fresh_cache(max_size: int = 100):
    """Context manager that starts with a fresh cache."""
    return CacheContextManager(max_size=max_size, clear_on_enter=True)


if __name__ == "__main__":
    # Test cache functionality
    print("Cache Manager Test")
    print("=" * 20)

    # Test config
    test_config = {
        "geometry": {"main": {"Mcw": 500}},
        "operating": {"Po_in_mbar": 200}
    }

    test_result = {"Nmc": 100, "active_fraction": 0.85}

    print(f"Initial cache stats: {get_cache_stats()}")

    # Test cache miss
    cached = get_cached_result(test_config, Po_mbar=200, Qw_mlhr=5)
    print(f"Cache miss result: {cached}")

    # Cache a result
    cache_simulation_result(test_config, test_result, Po_mbar=200, Qw_mlhr=5, computation_time=1.23)

    # Test cache hit
    cached = get_cached_result(test_config, Po_mbar=200, Qw_mlhr=5)
    print(f"Cache hit result: {cached}")

    print(f"Final cache stats: {get_cache_stats()}")

    # Test cache entries
    entries = get_cache_entries()
    print(f"Cache entries: {entries}")

    # Test with context manager
    with with_fresh_cache():
        print("Working with fresh cache...")
        print(f"Fresh cache stats: {get_cache_stats()}")