from __future__ import annotations

import json
import os
from dataclasses import dataclass
from typing import Optional

from app.logging_setup import get_logger


@dataclass
class TareState:
    offset_grams: float = 0.0


class TareStore:
    def __init__(self, path: str) -> None:
        self._path = path
        self._logger = get_logger(self.__class__.__name__)
        self._state = TareState()
        self._load()

    @property
    def offset_grams(self) -> float:
        return self._state.offset_grams

    def set_offset(self, offset_grams: float) -> None:
        self._state.offset_grams = offset_grams
        self._persist()
        self._logger.info("tare applied offset_grams=%.3f", offset_grams)

    def reset(self) -> None:
        self._state.offset_grams = 0.0
        self._persist()
        self._logger.info("tare reset")

    def _load(self) -> None:
        if not os.path.exists(self._path):
            return
        try:
            with open(self._path, "r", encoding="utf-8") as handle:
                data = json.load(handle)
            offset = float(data.get("offset_grams", 0.0))
            self._state.offset_grams = offset
        except Exception as exc:
            self._logger.warning("failed to load tare state: %s", exc)

    def _persist(self) -> None:
        directory = os.path.dirname(self._path)
        if directory:
            os.makedirs(directory, exist_ok=True)
        payload = {"offset_grams": self._state.offset_grams}
        with open(self._path, "w", encoding="utf-8") as handle:
            json.dump(payload, handle)

