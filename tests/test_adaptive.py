from app.stats import AdaptiveStats


def test_concurrency_decreases_after_errors():
    stats = AdaptiveStats()
    url = "http://example.com/api"

    for _ in range(5):
        stats.record(url, False, 100)
        stats.adjust(url, 3)

    assert stats.get_limit(url, 3) == 1


def test_concurrency_decreases_after_slow_responses():
    stats = AdaptiveStats()
    url = "http://example.com/api"

    for _ in range(3):
        stats.record(url, True, 3000)
        stats.adjust(url, 3)

    assert stats.get_limit(url, 3) == 1


def test_concurrency_increases_after_fast_success():
    stats = AdaptiveStats()
    url = "http://example.com/api"
    stats.limits[url] = 1

    for _ in range(2):
        stats.record(url, True, 100)
        stats.adjust(url, 3)

    assert stats.get_limit(url, 3) == 3
