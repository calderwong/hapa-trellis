from __future__ import annotations

import threading
import time

from .config import Settings
from .executor import TrellisExecutor
from .persistence import TrellisStore


class TrellisWorker:
    def __init__(self, settings: Settings, store: TrellisStore):
        self.settings = settings
        self.store = store
        self.executor = TrellisExecutor(settings, store)
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    @property
    def running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def start(self) -> None:
        if self.running:
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._loop, name="hapa-trellis-worker", daemon=True)
        self._thread.start()
        self.store.log_event("worker.started", {"poll_seconds": self.settings.worker_poll_seconds})

    def stop(self) -> None:
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=5)
        self.store.log_event("worker.stopped", {})

    def _loop(self) -> None:
        while not self._stop.is_set():
            task = self.store.claim_next_task()
            if task is None:
                time.sleep(self.settings.worker_poll_seconds)
                continue
            self.executor.execute(task)
