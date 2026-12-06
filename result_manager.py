
import threading


class ResultStore:
    def __init__(self):
        self.lock = threading.Lock()

        # Records already accepted by the server
        self.seen = set()

        # Completed and failed processing results
        self.results = {}

        # Processing statistics
        self.completed = 0
        self.failed = 0
        self.duplicates = 0

    def register(self, device_id, record_id):
        """Register a record before placing it in the task queue."""
        key = (device_id, record_id)

        with self.lock:
            if key in self.seen:
                self.duplicates += 1
                return False

            self.seen.add(key)
            return True

    def forget(self, device_id, record_id):
        key = (device_id, record_id)

        with self.lock:
            self.seen.discard(key)

    def add(self, result):
        key = (result["device_id"], result["record_id"])

        with self.lock:
            self.results[key] = result

            if result["status"] == "failed":
                self.failed += 1
            else:
                self.completed += 1

    def get(self, device_id, record_id):
        key = (device_id, record_id)

        with self.lock:
            return self.results.get(key)

    def get_all(self):
        with self.lock:
            return list(self.results.values())

    def snapshot(self):
        """Return a consistent copy of the statistics."""
        with self.lock:
            return {
                "completed": self.completed,
                "failed": self.failed,
                "duplicates": self.duplicates,
                "total_results": len(self.results)
            }
