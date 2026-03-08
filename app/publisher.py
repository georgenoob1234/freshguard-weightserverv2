from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

import requests

from app.logging_setup import get_logger
from app.models import PublishedWeightEvent


class Publisher:
    def __init__(self, base_url: str, path: str, timeout_seconds: float, source_id: str) -> None:
        self._url = f"{base_url}{path}"
        self._timeout_seconds = timeout_seconds
        self._source_id = source_id
        self._logger = get_logger(self.__class__.__name__)
        self._seq = 0

    @property
    def seq(self) -> int:
        return self._seq

    def publish(self, grams: float, timestamp: datetime) -> Optional[PublishedWeightEvent]:
        self._seq += 1
        timestamp_str = timestamp.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
        event = PublishedWeightEvent(
            grams=grams,
            timestamp=timestamp_str,
            source_id=self._source_id,
            seq=self._seq,
        )
        try:
            response = requests.post(
                self._url,
                json=event.dict(),
                timeout=self._timeout_seconds,
            )
            response.raise_for_status()
        except Exception as exc:
            self._logger.warning("publish failed: %s", exc)
            return None
        self._logger.info("publish success grams=%.3f seq=%s", grams, self._seq)
        return event
