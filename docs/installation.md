# Installation

## Requirements

- Python `3.11+`
- or Docker
- optional: a running Windrose server with exported `WindrosePlus` runtime files

## Option 1: Local Python

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Open:

- `http://127.0.0.1:8000/`
- `http://127.0.0.1:8000/docs`

## Option 2: Docker

```bash
docker build -t windrose-admin-dashboard .
docker run --rm -p 8000:8000 --env-file .env windrose-admin-dashboard
```

## Option 3: Docker Compose

```bash
cp .env.example .env
docker compose -f docker-compose.example.yml up --build
```

## Mock Mode

Default mode is mock mode:

- `WINDROSE_DASHBOARD_USE_MOCK_DATA=true`

This is enough to test the dashboard UI locally without a game server.

## Live Mode

To connect to a real Windrose server, provide paths for the live files:

- `WINDROSE_DASHBOARD_WINDROSE_STATUS_FILE`
- `WINDROSE_DASHBOARD_WINDROSE_LIVEMAP_FILE`
- `WINDROSE_DASHBOARD_WINDROSE_POIS_FILE`
- `WINDROSE_DASHBOARD_WINDROSE_POSTHUMOUS_FILE`
- `WINDROSE_DASHBOARD_WINDROSE_LOGS_DIR`
- `WINDROSE_DASHBOARD_WINDROSE_R5_LOG_FILE`

For admin actions such as teleportation, also configure:

- `WINDROSE_DASHBOARD_WINDROSE_RCON_SPOOL_DIR`
- `WINDROSE_DASHBOARD_WINDROSE_RCON_PASSWORD`

If your `windrose_plus.json` is mounted and readable, the app can also resolve
the RCON password from that file.

## Security Notes

- do not commit `.env`
- do not commit production paths
- do not publish real server IPs, passwords, or spool directories
- mount only the minimum files the dashboard needs
