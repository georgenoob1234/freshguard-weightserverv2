from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Optional

import serial

from app.logging_setup import get_logger
from app.models import ScaleFrame


class ScaleDriver:
    def __init__(self, port: str, baudrate: int, timeout: float) -> None:
        self._port = port
        self._baudrate = baudrate
        self._timeout = timeout
        self._serial: Optional[serial.Serial] = None
        self._buffer = ""
        self._logger = get_logger(self.__class__.__name__)
        self._frame_regex = re.compile(r"([SU])\s*([0-9]+\.?[0-9]*)\s*kg")

    @property
    def is_connected(self) -> bool:
        return self._serial is not None and self._serial.is_open

    def connect(self) -> None:
        if self.is_connected:
            return
        try:
            self._serial = serial.Serial(
                port=self._port,
                baudrate=self._baudrate,
                timeout=self._timeout,
            )
        except Exception:
            self._serial = None
            raise
        self._logger.info("serial connected port=%s baudrate=%s", self._port, self._baudrate)

    def close(self) -> None:
        if self._serial is not None:
            try:
                self._serial.close()
            finally:
                self._serial = None

    def read_frame(self) -> Optional[ScaleFrame]:
        if not self.is_connected:
            return None
        try:
            chunk = self._serial.read(128)
        except Exception:
            self.close()
            raise

        if not chunk:
            return None
        decoded = chunk.decode("ascii", errors="ignore")
        self._buffer += decoded
        if len(self._buffer) > 2048:
            self._buffer = self._buffer[-2048:]

        matches = list(self._frame_regex.finditer(self._buffer))
        if not matches:
            return None
        match = matches[-1]
        status = match.group(1)
        kg_value = float(match.group(2))
        self._buffer = self._buffer[match.end() :]
        raw_grams = kg_value * 1000.0
        frame = ScaleFrame(
            status=status, raw_grams=raw_grams, timestamp=datetime.now(timezone.utc)
        )
        return frame
