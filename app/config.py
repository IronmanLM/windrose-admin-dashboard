from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

DEFAULT_DATA_DIR = Path(
    os.environ.get(
        "WINDROSE_DASHBOARD_DATA_DIR",
        str(Path(__file__).resolve().parent.parent / "data"),
    )
)


@dataclass(frozen=True)
class Settings:
    use_mock_data: bool = os.environ.get("WINDROSE_DASHBOARD_USE_MOCK_DATA", "true").lower() == "true"
    data_dir: Path = DEFAULT_DATA_DIR
    log_file: Path | None = (
        Path(os.environ["WINDROSE_DASHBOARD_LOG_FILE"])
        if os.environ.get("WINDROSE_DASHBOARD_LOG_FILE")
        else None
    )
    windrose_status_file: Path | None = (
        Path(os.environ["WINDROSE_DASHBOARD_WINDROSE_STATUS_FILE"])
        if os.environ.get("WINDROSE_DASHBOARD_WINDROSE_STATUS_FILE")
        else None
    )
    windrose_livemap_file: Path | None = (
        Path(os.environ["WINDROSE_DASHBOARD_WINDROSE_LIVEMAP_FILE"])
        if os.environ.get("WINDROSE_DASHBOARD_WINDROSE_LIVEMAP_FILE")
        else None
    )
    windrose_pois_file: Path | None = (
        Path(os.environ["WINDROSE_DASHBOARD_WINDROSE_POIS_FILE"])
        if os.environ.get("WINDROSE_DASHBOARD_WINDROSE_POIS_FILE")
        else None
    )
    windrose_posthumous_file: Path | None = (
        Path(os.environ["WINDROSE_DASHBOARD_WINDROSE_POSTHUMOUS_FILE"])
        if os.environ.get("WINDROSE_DASHBOARD_WINDROSE_POSTHUMOUS_FILE")
        else None
    )
    windrose_logs_dir: Path | None = (
        Path(os.environ["WINDROSE_DASHBOARD_WINDROSE_LOGS_DIR"])
        if os.environ.get("WINDROSE_DASHBOARD_WINDROSE_LOGS_DIR")
        else None
    )
    windrose_r5_log_file: Path | None = (
        Path(os.environ["WINDROSE_DASHBOARD_WINDROSE_R5_LOG_FILE"])
        if os.environ.get("WINDROSE_DASHBOARD_WINDROSE_R5_LOG_FILE")
        else None
    )
    windrose_plus_config_file: Path | None = (
        Path(os.environ["WINDROSE_DASHBOARD_WINDROSE_PLUS_CONFIG_FILE"])
        if os.environ.get("WINDROSE_DASHBOARD_WINDROSE_PLUS_CONFIG_FILE")
        else None
    )
    character_cache_file: Path = Path(
        os.environ.get(
            "WINDROSE_DASHBOARD_CHARACTER_CACHE_FILE",
            str(DEFAULT_DATA_DIR / "live_character_cache.json"),
        )
    )
    address_book_file: Path = Path(
        os.environ.get(
            "WINDROSE_DASHBOARD_ADDRESS_BOOK_FILE",
            str(DEFAULT_DATA_DIR / "address_book.json"),
        )
    )
    death_markers_file: Path = Path(
        os.environ.get(
            "WINDROSE_DASHBOARD_DEATH_MARKERS_FILE",
            str(DEFAULT_DATA_DIR / "death_markers.json"),
        )
    )
    posthumous_state_file: Path = Path(
        os.environ.get(
            "WINDROSE_DASHBOARD_POSTHUMOUS_STATE_FILE",
            str(DEFAULT_DATA_DIR / "posthumous_state.json"),
        )
    )
    player_tracker_file: Path = Path(
        os.environ.get(
            "WINDROSE_DASHBOARD_PLAYER_TRACKER_FILE",
            str(DEFAULT_DATA_DIR / "player_tracker.json"),
        )
    )
    windrose_rcon_spool_dir: Path | None = (
        Path(os.environ["WINDROSE_DASHBOARD_WINDROSE_RCON_SPOOL_DIR"])
        if os.environ.get("WINDROSE_DASHBOARD_WINDROSE_RCON_SPOOL_DIR")
        else None
    )
    windrose_rcon_password: str | None = os.environ.get("WINDROSE_DASHBOARD_WINDROSE_RCON_PASSWORD")
    command_queue: Path | None = (
        Path(os.environ["WINDROSE_DASHBOARD_COMMAND_QUEUE"])
        if os.environ.get("WINDROSE_DASHBOARD_COMMAND_QUEUE")
        else None
    )


settings = Settings()
