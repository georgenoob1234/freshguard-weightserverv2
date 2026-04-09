from __future__ import annotations

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        populate_by_name=True,
    )

    host: str = Field("0.0.0.0", alias="HOST")
    port: int = Field(8100, alias="PORT")
    log_level: str = Field("INFO", alias="LOG_LEVEL")
    scale_port: str = Field("/dev/ttyUSB0", alias="SCALE_PORT")
    scale_baudrate: int = Field(9600, alias="SCALE_BAUDRATE")
    scale_timeout: float = Field(0.2, alias="SCALE_TIMEOUT")
    zero_epsilon_grams: float = Field(2.0, alias="ZERO_EPSILON_GRAMS")
    publish_epsilon_grams: float = Field(5.0, alias="PUBLISH_EPSILON_GRAMS")
    main_server_url: str = Field("http://localhost:8000", alias="MAIN_SERVER_URL")
    main_server_weight_path: str = Field("/weight", alias="MAIN_SERVER_WEIGHT_PATH")
    source_id: str = Field("scale-1", alias="SOURCE_ID")
    tare_state_path: str = Field("./data/tare_state.json", alias="TARE_STATE_PATH")
    serial_poll_interval_seconds: float = Field(
        0.05, alias="SERIAL_POLL_INTERVAL_SECONDS"
    )
    http_publish_timeout_seconds: float = Field(
        3.0, alias="HTTP_PUBLISH_TIMEOUT_SECONDS"
    )
    log_publish_suppressed: bool = Field(
        False, alias="LOG_PUBLISH_SUPPRESSED"
    )
    # When false, GET /health returns ok even if the serial device is not open (e.g. Docker without USB).
    health_require_serial: bool = Field(True, alias="HEALTH_REQUIRE_SERIAL")


def get_settings() -> Settings:
    return Settings()
