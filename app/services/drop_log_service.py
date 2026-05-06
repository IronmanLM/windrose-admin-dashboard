from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path


@dataclass(frozen=True)
class DropPoint:
    drop_id: str
    x: float
    y: float
    z: float
    active: bool
    updated_at: datetime
    removed_at: datetime | None = None


class DropLogService:
    _ADD_RE = re.compile(r"Added Actor_Drop ([A-F0-9]+)")
    _UPDATE_RE = re.compile(
        r"Updated Actor_Drop ([A-F0-9]+) position to \(([^,]+), ([^,]+), ([^)]+)\)"
    )
    _ERASE_RE = re.compile(r"Erased Actor_Drop ([A-F0-9]+)")
    _TS_RE = re.compile(r"\[(\d{4})\.(\d{2})\.(\d{2})-(\d{2})\.(\d{2})\.(\d{2})")

    def __init__(self, log_file: Path | None, active_freshness_minutes: int | None = None) -> None:
        self.log_file = log_file
        self.active_freshness = (
            timedelta(minutes=active_freshness_minutes)
            if active_freshness_minutes is not None
            else None
        )

    def list_drops(self, limit: int = 60) -> list[DropPoint]:
        if self.log_file is None or not self.log_file.exists():
            return []

        records: dict[str, dict] = {}
        now = datetime.now(UTC)

        for raw_line in self.log_file.read_text(encoding="utf-8", errors="ignore").splitlines():
            if "Actor_Drop" not in raw_line:
                continue

            timestamp = self._parse_timestamp(raw_line) or now

            add_match = self._ADD_RE.search(raw_line)
            if add_match:
                drop_id = add_match.group(1)
                record = records.setdefault(drop_id, {"drop_id": drop_id})
                record["active"] = True
                record["updated_at"] = timestamp
                record.setdefault("x", None)
                record.setdefault("y", None)
                record.setdefault("z", None)
                record["removed_at"] = None
                continue

            update_match = self._UPDATE_RE.search(raw_line)
            if update_match:
                drop_id = update_match.group(1)
                x = float(update_match.group(2))
                y = float(update_match.group(3))
                z = float(update_match.group(4))
                records[drop_id] = {
                    "drop_id": drop_id,
                    "x": x,
                    "y": y,
                    "z": z,
                    "active": True,
                    "updated_at": timestamp,
                    "removed_at": None,
                }
                continue

            erase_match = self._ERASE_RE.search(raw_line)
            if erase_match:
                drop_id = erase_match.group(1)
                record = records.setdefault(drop_id, {"drop_id": drop_id})
                record["active"] = False
                record["removed_at"] = timestamp
                record["updated_at"] = timestamp

        points: list[DropPoint] = []
        for record in records.values():
            x = record.get("x")
            y = record.get("y")
            z = record.get("z")
            if not isinstance(x, (int, float)) or not isinstance(y, (int, float)):
                continue

            active = bool(record.get("active", False))
            removed_at = record.get("removed_at")
            updated_at = record.get("updated_at") or now
            if not active:
                continue
            if (
                self.active_freshness is not None
                and isinstance(updated_at, datetime)
                and now - updated_at > self.active_freshness
            ):
                continue

            points.append(
                DropPoint(
                    drop_id=record["drop_id"],
                    x=float(x),
                    y=float(y),
                    z=float(z) if isinstance(z, (int, float)) else 0.0,
                    active=active,
                    updated_at=updated_at,
                    removed_at=removed_at if isinstance(removed_at, datetime) else None,
                )
            )

        points.sort(key=lambda point: (point.active, point.updated_at), reverse=True)
        return points[:limit]

    def _parse_timestamp(self, raw_line: str) -> datetime | None:
        match = self._TS_RE.search(raw_line)
        if not match:
            return None
        year, month, day, hour, minute, second = [int(part) for part in match.groups()]
        return datetime(year, month, day, hour, minute, second, tzinfo=UTC)
