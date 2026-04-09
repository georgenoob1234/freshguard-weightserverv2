from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.models import (
    CurrentReadResponse,
    HealthResponse,
    LastStableReadResponse,
    StatusResponse,
    TareActionResponse,
    TareStateResponse,
)
from app.service import WeightService


def create_router(service: WeightService) -> APIRouter:
    router = APIRouter()

    @router.get("/health", response_model=HealthResponse)
    def health() -> HealthResponse:
        if not service.settings.health_require_serial:
            return HealthResponse(status="ok")
        if service.serial_connected:
            return HealthResponse(status="ok")
        raise HTTPException(status_code=503, detail="Serial connection unavailable")

    @router.get("/status", response_model=StatusResponse)
    def status() -> StatusResponse:
        current = service.get_current()
        last_stable = service.last_stable_effective()
        return StatusResponse(
            service_status="running",
            serial_connected=service.serial_connected,
            scale_port=service.settings.scale_port,
            last_raw_status=current.status,
            last_raw_grams=current.raw_grams,
            last_effective_grams=current.effective_grams,
            last_stable_effective_grams=last_stable,
            last_published_stable_grams=service.last_published_stable(),
            last_frame_at=current.timestamp.isoformat() if current.timestamp else None,
            last_publish_at=service.last_publish_at().isoformat()
            if service.last_publish_at()
            else None,
            tare_offset=service.tare_offset(),
            source_id=service.settings.source_id,
            seq=service.seq,
            last_error=service.last_error(),
        )

    @router.get("/read/current", response_model=CurrentReadResponse)
    def read_current() -> CurrentReadResponse:
        current = service.get_current()
        return CurrentReadResponse(
            status=current.status,
            raw_grams=current.raw_grams,
            effective_grams=current.effective_grams,
            timestamp=current.timestamp.isoformat() if current.timestamp else None,
        )

    @router.get("/read/last-stable", response_model=LastStableReadResponse)
    def read_last_stable() -> LastStableReadResponse:
        grams, timestamp = service.get_last_stable()
        return LastStableReadResponse(
            effective_grams=grams,
            timestamp=timestamp.isoformat() if timestamp else None,
        )

    @router.get("/tare", response_model=TareStateResponse)
    def get_tare() -> TareStateResponse:
        tare_offset = service.tare_offset()
        return TareStateResponse(tare_offset=tare_offset, tare_active=tare_offset != 0.0)

    @router.post("/tare", response_model=TareActionResponse)
    def apply_tare() -> TareActionResponse:
        success, message = service.apply_tare()
        if not success:
            raise HTTPException(status_code=400, detail=message)
        return TareActionResponse(
            success=True,
            tare_offset=service.tare_offset(),
            message=message,
        )

    @router.post("/tare/reset", response_model=TareActionResponse)
    def reset_tare() -> TareActionResponse:
        service.reset_tare()
        return TareActionResponse(
            success=True,
            tare_offset=service.tare_offset(),
            message="Tare reset to 0.0 grams.",
        )

    return router
