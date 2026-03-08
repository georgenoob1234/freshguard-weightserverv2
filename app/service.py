from __future__ import annotations

import threading
import time
from dataclasses import dataclass
from datetime import datetime
from typing import Optional

from app.config import Settings
from app.driver import ScaleDriver
from app.logging_setup import get_logger
from app.models import ScaleFrame
from app.publisher import Publisher
from app.tare_store import TareStore


@dataclass
class CurrentReading:
    status: Optional[str] = None
    raw_grams: Optional[float] = None
    effective_grams: Optional[float] = None
    timestamp: Optional[datetime] = None


class WeightService:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._driver = ScaleDriver(
            port=settings.scale_port,
            baudrate=settings.scale_baudrate,
            timeout=settings.scale_timeout,
        )
        self._publisher = Publisher(
            base_url=settings.main_server_url,
            path=settings.main_server_weight_path,
            timeout_seconds=settings.http_publish_timeout_seconds,
            source_id=settings.source_id,
        )
        self._tare_store = TareStore(settings.tare_state_path)
        self._logger = get_logger(self.__class__.__name__)
        self._lock = threading.Lock()
        self._current = CurrentReading()
        self._last_stable_effective: Optional[float] = None
        self._last_published_stable: Optional[float] = None
        self._last_publish_at: Optional[datetime] = None
        self._last_error: Optional[str] = None
        self._running = False

    @property
    def serial_connected(self) -> bool:
        return self._driver.is_connected

    @property
    def settings(self) -> Settings:
        return self._settings

    @property
    def seq(self) -> int:
        return self._publisher.seq

    def start(self) -> None:
        if self._running:
            return
        self._running = True
        thread = threading.Thread(target=self._run_loop, daemon=True)
        thread.start()

    def stop(self) -> None:
        self._running = False

    def tare_offset(self) -> float:
        return self._tare_store.offset_grams

    def apply_tare(self) -> tuple[bool, str]:
        with self._lock:
            if self._current.status != "S" or self._current.raw_grams is None:
                return False, "No stable reading available for tare."
            offset = float(self._current.raw_grams)
        self._tare_store.set_offset(offset)
        return True, f"Tare set to {offset:.3f} grams."

    def set_last_error(self, message: Optional[str]) -> None:
        self._last_error = message

    def reset_tare(self) -> None:
        self._tare_store.reset()

    def get_current(self) -> CurrentReading:
        with self._lock:
            return CurrentReading(
                status=self._current.status,
                raw_grams=self._current.raw_grams,
                effective_grams=self._current.effective_grams,
                timestamp=self._current.timestamp,
            )

    def get_last_stable(self) -> tuple[Optional[float], Optional[datetime]]:
        with self._lock:
            timestamp = self._current.timestamp if self._current.status == "S" else None
            return self._last_stable_effective, timestamp

    def last_publish_at(self) -> Optional[datetime]:
        return self._last_publish_at

    def last_error(self) -> Optional[str]:
        return self._last_error

    def last_published_stable(self) -> Optional[float]:
        return self._last_published_stable

    def last_stable_effective(self) -> Optional[float]:
        return self._last_stable_effective

    def _run_loop(self) -> None:
        while self._running:
            try:
                if not self._driver.is_connected:
                    self._driver.connect()
                frame = self._driver.read_frame()
                if frame:
                    self._handle_frame(frame)
            except Exception as exc:
                self._last_error = str(exc)
                self._logger.warning("serial error: %s", exc)
                time.sleep(self._settings.serial_poll_interval_seconds)
            time.sleep(self._settings.serial_poll_interval_seconds)

    def _handle_frame(self, frame: ScaleFrame) -> None:
        effective = frame.raw_grams - self._tare_store.offset_grams
        if abs(effective) <= self._settings.zero_epsilon_grams:
            effective = 0.0

        with self._lock:
            self._current = CurrentReading(
                status=frame.status,
                raw_grams=frame.raw_grams,
                effective_grams=effective,
                timestamp=frame.timestamp,
            )
            if frame.status == "S":
                self._last_stable_effective = effective
            self._last_error = None
        self._logger.debug(
            "frame parsed status=%s raw=%.3f effective=%.3f",
            frame.status,
            frame.raw_grams,
            effective,
        )

        if frame.status != "S":
            return
        if self._should_publish(effective):
            event = self._publisher.publish(effective, frame.timestamp)
            if event:
                with self._lock:
                    self._last_published_stable = effective
                    self._last_publish_at = frame.timestamp
            else:
                self._logger.warning(
                    "publish failed effective=%.3f", effective
                )

    def _should_publish(self, effective: float) -> bool:
        with self._lock:
            last_published = self._last_published_stable
        if last_published is None:
            return True
        if abs(effective - last_published) >= self._settings.publish_epsilon_grams:
            return True
        if effective == 0.0 and abs(last_published) >= self._settings.publish_epsilon_grams:
            return True
        if self._settings.log_publish_suppressed:
            self._logger.info(
                "publish suppressed effective=%.3f last=%.3f",
                effective,
                last_published,
            )
        return False
