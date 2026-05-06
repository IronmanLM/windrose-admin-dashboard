from __future__ import annotations

import json
from pathlib import Path

from app.models import LogEntry


class LogService:
    def __init__(
        self,
        data_dir: Path,
        log_file: Path | None = None,
        windrose_logs_dir: Path | None = None,
    ) -> None:
        self.mock_log_path = data_dir / "mock_logs.jsonl"
        self.log_file = log_file
        self.windrose_logs_dir = windrose_logs_dir

    def read_logs(self, limit: int = 100) -> list[LogEntry]:
        path = self.log_file or self._resolve_live_log_path() or self.mock_log_path
        lines = [line for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
        selected = lines[-limit:]
        return [self._parse_line(line) for line in selected]

    def _resolve_live_log_path(self) -> Path | None:
        if self.windrose_logs_dir is None or not self.windrose_logs_dir.exists():
            return None
        files = sorted(self.windrose_logs_dir.glob("*.log"))
        return files[-1] if files else None

    def _parse_line(self, line: str) -> LogEntry:
        payload = json.loads(line)
        if "timestamp" in payload:
            return LogEntry.model_validate(payload)

        event_name = payload.get("ev", "windrose_plus")
        event_payload = payload.get("payload", {})
        message = self._format_live_message(event_name, event_payload)
        level = self._infer_level(event_name, message)
        return LogEntry.model_validate(
            {
                "timestamp": payload.get("ts"),
                "level": level,
                "source": event_name,
                "message": message,
            }
        )

    def _format_live_message(self, event_name: str, payload: dict) -> str:
        if event_name == "heartbeat":
            return (
                f"mode={payload.get('mode', 'unknown')} "
                f"players={payload.get('player_count', 0)} "
                f"uptime={payload.get('uptime_sec', 0)}s"
            )

        important_keys = [
            "mode",
            "player_count",
            "reason",
            "module",
            "err",
            "detail",
            "path",
            "version",
            "last_error",
        ]
        pairs = [f"{key}={payload[key]}" for key in important_keys if payload.get(key)]
        if pairs:
            return ", ".join(pairs)
        if payload:
            compact = ", ".join(f"{key}={value}" for key, value in list(payload.items())[:4])
            return compact
        return event_name

    def _infer_level(self, event_name: str, message: str) -> str:
        haystack = f"{event_name} {message}".lower()
        if any(token in haystack for token in ("error", "fail", "fatal")):
            return "ERROR"
        if any(token in haystack for token in ("warn", "unsupported")):
            return "WARN"
        return "INFO"
