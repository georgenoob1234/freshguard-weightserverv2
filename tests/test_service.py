from __future__ import annotations

from datetime import datetime, timezone

import pytest

from app.config import Settings
from app.models import ScaleFrame
from app.service import WeightService


class DummyPublisher:
    def __init__(self) -> None:
        self.published = []
        self.seq = 0

    def publish(self, grams: float, timestamp: datetime):
        self.seq += 1
        self.published.append((grams, timestamp))
        return True


class DummyTareStore:
    def __init__(self, offset: float = 0.0) -> None:
        self.offset_grams = offset

    def set_offset(self, offset_grams: float) -> None:
        self.offset_grams = offset_grams

    def reset(self) -> None:
        self.offset_grams = 0.0


def make_service(zero_eps: float = 2.0, publish_eps: float = 5.0) -> WeightService:
    settings = Settings(
        zero_epsilon_grams=zero_eps,
        publish_epsilon_grams=publish_eps,
        main_server_url="http://example",
        main_server_weight_path="/weight",
    )
    service = WeightService(settings)
    service._publisher = DummyPublisher()
    service._tare_store = DummyTareStore()
    return service


def make_frame(status: str, grams: float) -> ScaleFrame:
    return ScaleFrame(
        status=status,
        raw_grams=grams,
        timestamp=datetime(2026, 3, 8, 12, 0, 0, tzinfo=timezone.utc),
    )


def test_zero_epsilon_clamps_to_zero() -> None:
    service = make_service(zero_eps=2.0)
    frame = make_frame("S", 1.5)
    service._handle_frame(frame)
    current = service.get_current()
    assert current.effective_grams == 0.0


def test_unstable_frames_do_not_publish() -> None:
    service = make_service()
    frame = make_frame("U", 100.0)
    service._handle_frame(frame)
    assert service._publisher.published == []


def test_first_stable_publishes() -> None:
    service = make_service()
    frame = make_frame("S", 100.0)
    service._handle_frame(frame)
    assert len(service._publisher.published) == 1


def test_stable_publish_suppressed_within_epsilon() -> None:
    service = make_service(publish_eps=5.0)
    service._handle_frame(make_frame("S", 100.0))
    service._handle_frame(make_frame("S", 103.0))
    assert len(service._publisher.published) == 1


def test_stable_publish_when_delta_exceeds_epsilon() -> None:
    service = make_service(publish_eps=5.0)
    service._handle_frame(make_frame("S", 100.0))
    service._handle_frame(make_frame("S", 106.0))
    assert len(service._publisher.published) == 2


def test_return_to_zero_after_load_publishes() -> None:
    service = make_service(publish_eps=5.0)
    service._handle_frame(make_frame("S", 100.0))
    service._handle_frame(make_frame("S", 0.0))
    assert len(service._publisher.published) == 2


def test_tare_requires_stable() -> None:
    service = make_service()
    service._handle_frame(make_frame("U", 100.0))
    success, _ = service.apply_tare()
    assert not success


def test_tare_uses_raw_grams() -> None:
    service = make_service()
    service._handle_frame(make_frame("S", 120.0))
    success, _ = service.apply_tare()
    assert success
    assert service.tare_offset() == 120.0

