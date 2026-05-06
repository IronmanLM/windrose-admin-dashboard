# Windrose Admin Dashboard

Web dashboard for administering a Windrose server with a themed control panel,
live map, player tracking, address book, logs, and server-side admin actions.

This repository is a clean, publishable version of the project:

- no private infrastructure paths
- no personal server IPs
- no secrets or credentials
- no production-specific deployment files

## Features

- live member list with current coordinates
- themed expedition / pirate dashboard UI
- live map with players, POI, resources, creatures, drops, and post-mortem caches
- teleport to coordinates or another player
- persistent address book for saved locations
- post-mortem cache tracking helpers
- live server log viewer
- item catalog tab prepared from extracted Windrose references

## Tech Stack

- `FastAPI` backend
- static frontend in `web/`
- optional `WindrosePlus` / `UE4SS` integration for live data and admin commands
- mock mode for local development without a running game server

## Repository Layout

- `app/` API and backend services
- `web/` dashboard frontend
- `data/` mock data and reference catalog files
- `mods/` example Lua mod skeleton
- `docs/` install and architecture notes
- `tools/` helper scripts for catalog extraction

## Quick Start

### Local Python run

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open:

- `http://127.0.0.1:8000/`
- `http://127.0.0.1:8000/docs`

### Docker run

```bash
docker build -t windrose-admin-dashboard .
docker run --rm -p 8000:8000 windrose-admin-dashboard
```

### Docker Compose example

See [docker-compose.example.yml](docker-compose.example.yml).

## Configuration

Copy `.env.example` to `.env` and adapt as needed.

Important variables:

- `WINDROSE_DASHBOARD_USE_MOCK_DATA`
- `WINDROSE_DASHBOARD_DATA_DIR`
- `WINDROSE_DASHBOARD_WINDROSE_STATUS_FILE`
- `WINDROSE_DASHBOARD_WINDROSE_LIVEMAP_FILE`
- `WINDROSE_DASHBOARD_WINDROSE_POIS_FILE`
- `WINDROSE_DASHBOARD_WINDROSE_POSTHUMOUS_FILE`
- `WINDROSE_DASHBOARD_WINDROSE_LOGS_DIR`
- `WINDROSE_DASHBOARD_WINDROSE_R5_LOG_FILE`
- `WINDROSE_DASHBOARD_WINDROSE_PLUS_CONFIG_FILE`
- `WINDROSE_DASHBOARD_WINDROSE_RCON_SPOOL_DIR`
- `WINDROSE_DASHBOARD_WINDROSE_RCON_PASSWORD`

## Running Against A Real Windrose Server

For live mode, the dashboard expects exported files from your Windrose runtime,
typically provided by `WindrosePlus`.

Common live inputs:

- `server_status.json`
- `livemap_data.json`
- `pois.json`
- `posthumous_containers.json`
- `R5.log`
- writable `rcon` spool directory

You can mount those files read-only into the container and provide the spool
directory as a writable mount.

## Installation Guide

Detailed setup steps are in:

- [docs/installation.md](docs/installation.md)
- [docs/architecture.md](docs/architecture.md)

## Windrose Modding Notes

- `R5BusinessRules` data is typically JSON-based
- live runtime logic and admin actions are better handled through `UE4SS/Lua`
- some server-side state may need `RocksDB` or runtime hooks rather than asset edits

## Status

This project is functional as a dashboard foundation and includes a live mode
integration path, but some advanced Windrose admin features still depend on
game-specific runtime support.
