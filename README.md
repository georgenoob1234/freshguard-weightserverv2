# WeightServer

WeightServer is a standalone FastAPI service that connects to a serial scale, parses `S/U` frames, applies tare and software-zero logic locally, and publishes only meaningful stable weights to MainServer.

## Environment variables

| Variable | Default | Description |
| --- | --- | --- |
| `HOST` | `0.0.0.0` | Host to bind the HTTP server. |
| `PORT` | `8100` | Port for the HTTP server. |
| `LOG_LEVEL` | `INFO` | Logging level. |
| `SCALE_PORT` | `/dev/ttyUSB0` | Serial device path for the scale. |
| `SCALE_BAUDRATE` | `9600` | Serial baudrate. |
| `SCALE_TIMEOUT` | `0.2` | Serial read timeout in seconds. |
| `ZERO_EPSILON_GRAMS` | `2.0` | Clamp effective grams to zero within this range. |
| `PUBLISH_EPSILON_GRAMS` | `5.0` | Minimum stable delta to publish. |
| `MAIN_SERVER_URL` | `http://localhost:8000` | MainServer base URL. |
| `MAIN_SERVER_WEIGHT_PATH` | `/weight` | Weight endpoint path. |
| `SOURCE_ID` | `scale-1` | Source identifier in publish payloads. |
| `TARE_STATE_PATH` | `./data/tare_state.json` | Path to persist tare state. |
| `SERIAL_POLL_INTERVAL_SECONDS` | `0.05` | Poll interval between serial reads. |
| `HTTP_PUBLISH_TIMEOUT_SECONDS` | `3.0` | HTTP publish timeout seconds. |
| `LOG_PUBLISH_SUPPRESSED` | `false` | Enable logging when stable publishes are suppressed. |

## Install

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8100
```

Optionally create a `.env` file (see `.env.example`) to configure the service.

## Tare behavior

- `POST /tare` applies tare only when the latest reading is stable (`S`).
- `POST /tare/reset` resets tare to `0.0` grams.
- Tare is persisted to `TARE_STATE_PATH`.

## `S` vs `U`

- `S` means the scale reports a stable reading. These frames are eligible for publish.
- `U` means unstable. These frames are never published.

## Silence after stable

Some scales stop sending frames when stable and unchanged. This is expected. Health is based on serial connection state, not on recent frames.

## API endpoints

- `GET /health`
- `GET /status`
- `GET /read/current`
- `GET /read/last-stable`
- `GET /tare`
- `POST /tare`
- `POST /tare/reset`
