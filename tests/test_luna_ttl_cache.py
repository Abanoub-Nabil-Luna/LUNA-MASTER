"""اختبارات luna_ttl_cache — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_ttl_cache import TTLCache


class FakeClock:
    def __init__(self, start=0.0):
        self.now = start

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds


def test_set_get():
    clock = FakeClock()
    c = TTLCache(ttl=10, clock=clock)
    c.set("k", 42)
    assert c.get("k") == 42


def test_expiry():
    clock = FakeClock()
    c = TTLCache(ttl=5, clock=clock)
    c.set("k", "v")
    clock.advance(4)
    assert c.get("k") == "v"
    clock.advance(2)
    assert c.get("k") is None


def test_per_item_ttl():
    clock = FakeClock()
    c = TTLCache(ttl=100, clock=clock)
    c.set("a", 1, ttl=3)
    c.set("b", 2)
    clock.advance(4)
    assert c.get("a") is None
    assert c.get("b") == 2


def test_get_default():
    c = TTLCache(ttl=10, clock=FakeClock())
    assert c.get("missing", 0) == 0


def test_has_and_delete():
    clock = FakeClock()
    c = TTLCache(ttl=10, clock=clock)
    c.set("k", 1)
    assert c.has("k") is True
    assert c.delete("k") is True
    assert c.delete("k") is False
    assert c.has("k") is False


def test_expiry_invalidates_has():
    clock = FakeClock()
    c = TTLCache(ttl=2, clock=clock)
    c.set("k", 1)
    clock.advance(3)
    assert c.has("k") is False


def test_purge_expired():
    clock = FakeClock()
    c = TTLCache(ttl=5, clock=clock)
    c.set("a", 1)
    c.set("b", 2)
    clock.advance(6)
    assert c.purge_expired() == 2
    assert len(c) == 0


def test_keys_items_only_alive():
    clock = FakeClock()
    c = TTLCache(ttl=5, clock=clock)
    c.set("live", "L")
    c.set("dead", "D", ttl=1)
    clock.advance(2)
    assert c.keys() == ["live"]
    assert c.items() == [("live", "L")]


def test_max_size_eviction():
    c = TTLCache(ttl=100, max_size=2, clock=FakeClock())
    c.set("a", 1)
    c.set("b", 2)
    c.set("c", 3)
    assert len(c) <= 2


def test_max_size_validation():
    clock = FakeClock()
    for bad_ttl in [0, -1]:
        try:
            TTLCache(ttl=bad_ttl, clock=clock)
            assert False, "expected ValueError"
        except ValueError:
            pass


def test_stats_hit_rate():
    c = TTLCache(ttl=10, clock=FakeClock())
    c.set("k", 1)
    c.get("k")
    c.get("nope")
    s = c.stats()
    assert s["hits"] == 1 and s["misses"] == 1
    assert s["hit_rate"] == 0.5


def test_ttl_of():
    clock = FakeClock()
    c = TTLCache(ttl=10, clock=clock)
    c.set("k", 1)
    assert c.ttl_of("k") == 10.0
    clock.advance(3)
    assert c.ttl_of("k") == 7.0
    assert c.ttl_of("ghost") is None


def test_clear():
    c = TTLCache(ttl=10, clock=FakeClock())
    c.set("a", 1)
    c.clear()
    assert len(c) == 0
