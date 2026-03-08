from __future__ import annotations

from fastapi import FastAPI

from app.api import create_router
from app.config import get_settings
from app.logging_setup import setup_logging
from app.service import WeightService


settings = get_settings()
setup_logging(settings.log_level)
service = WeightService(settings)

app = FastAPI(title="WeightServer")
app.include_router(create_router(service))


@app.on_event("startup")
def on_startup() -> None:
    service.start()


@app.on_event("shutdown")
def on_shutdown() -> None:
    service.stop()

