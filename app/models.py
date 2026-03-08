from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field


class ScaleFrame(BaseModel):
    status: Literal["S", "U"]
    raw_grams: float
    timestamp: datetime


class HealthResponse(BaseModel):
    status: str = Field(..., description="health status")


class StatusResponse(BaseModel):
    service_status: str
    serial_connected: bool
    scale_port: str
    last_raw_status: Optional[str]
    last_raw_grams: Optional[float]
    last_effective_grams: Optional[float]
    last_stable_effective_grams: Optional[float]
    last_published_stable_grams: Optional[float]
    last_frame_at: Optional[str]
    last_publish_at: Optional[str]
    tare_offset: float
    source_id: str
    seq: int
    last_error: Optional[str]


class CurrentReadResponse(BaseModel):
    status: Optional[str]
    raw_grams: Optional[float]
    effective_grams: Optional[float]
    timestamp: Optional[str]


class LastStableReadResponse(BaseModel):
    effective_grams: Optional[float]
    timestamp: Optional[str]


class TareStateResponse(BaseModel):
    tare_offset: float
    tare_active: bool


class TareActionResponse(BaseModel):
    success: bool
    tare_offset: float
    message: str


class PublishedWeightEvent(BaseModel):
    grams: float
    timestamp: str
    source_id: str
    seq: int

