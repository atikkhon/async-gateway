from collections import defaultdict, deque


class AdaptiveStats:
    def __init__(self, window_size=20):
        self.window_size = window_size
        self.history = defaultdict(lambda: deque(maxlen=window_size))
        self.limits = {}

    def record(self, url, success, elapsed_ms):
        self.history[url].append({"success": success, "elapsed_ms": elapsed_ms})

    def get_limit(self, url, max_concurrent):
        if url not in self.limits:
            self.limits[url] = max_concurrent
        return self.limits[url]

    def adjust(self, url, max_concurrent):
        items = list(self.history[url])
        current = self.get_limit(url, max_concurrent)

        if len(items) == 0:
            return current

        success_count = sum(1 for item in items if item["success"])
        success_rate = success_count / len(items)
        avg_ms = sum(item["elapsed_ms"] for item in items) / len(items)
        error_rate = 1 - success_rate

        if error_rate > 0.30 or avg_ms > 2000:
            current = max(1, current - 1)
        elif success_rate >= 0.90 and avg_ms < 500:
            current = min(max_concurrent, current + 1)

        self.limits[url] = current
        return current

    def info(self, url, max_concurrent):
        items = list(self.history[url])
        if len(items) == 0:
            return {
                "success_rate": 1,
                "avg_ms": 0,
                "adjusted_concurrency": self.get_limit(url, max_concurrent),
            }

        success_count = sum(1 for item in items if item["success"])
        success_rate = success_count / len(items)
        avg_ms = sum(item["elapsed_ms"] for item in items) / len(items)

        return {
            "success_rate": round(success_rate, 2),
            "avg_ms": round(avg_ms, 2),
            "adjusted_concurrency": self.get_limit(url, max_concurrent),
        }

    def export(self, urls, max_concurrent):
        result = {}
        for url in urls:
            result[url] = self.info(url, max_concurrent)
        return result
