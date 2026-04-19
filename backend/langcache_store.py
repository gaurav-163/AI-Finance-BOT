import threading
import time
from typing import Optional


class LangCacheStore:
    """Lightweight TTL cache used as the app's LangCache backend."""

    def __init__(self, api_key: str = ""):
        self.api_key = api_key
        self._store = {}
        self._lock = threading.Lock()

    def _purge_expired(self):
        now = time.time()
        expired_keys = [k for k, (_, exp) in self._store.items() if exp is not None and exp <= now]
        for key in expired_keys:
            self._store.pop(key, None)

    def setex(self, key: str, ttl_seconds: int, value: bytes) -> None:
        expires_at = time.time() + max(0, int(ttl_seconds))
        with self._lock:
            self._store[key] = (value, expires_at)
            self._purge_expired()

    def get(self, key: str) -> Optional[bytes]:
        with self._lock:
            self._purge_expired()
            item = self._store.get(key)
            if not item:
                return None
            value, _ = item
            return value

    def delete(self, key: str) -> None:
        with self._lock:
            self._store.pop(key, None)
