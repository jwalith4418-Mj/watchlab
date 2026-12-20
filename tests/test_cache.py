from __future__ import annotations

from support import FakeClock

from watchlab.cache import MISSING, TTLCache


def test_values_expire_after_the_ttl() -> None:
    clock = FakeClock()
    cache = TTLCache(ttl=60.0, clock=clock)
    cache.set("key", "value")
    assert cache.get("key") == "value"
    clock.now += 59
    assert cache.get("key") == "value"
    clock.now += 2
    assert cache.get("key") is MISSING


def test_missing_key_is_distinct_from_a_stored_none() -> None:
    cache = TTLCache(clock=FakeClock())
    assert cache.get("absent") is MISSING
    cache.set("absent", None)
    assert cache.get("absent") is None


def test_bounded_size_drops_the_oldest_entry() -> None:
    cache = TTLCache(max_entries=2, clock=FakeClock())
    cache.set("a", 1)
    cache.set("b", 2)
    cache.set("c", 3)
    assert len(cache) == 2
    assert cache.get("a") is MISSING


def test_clear_empties_the_cache() -> None:
    cache = TTLCache(clock=FakeClock())
    cache.set("a", 1)
    cache.clear()
    assert len(cache) == 0
