from __future__ import annotations

import json
import threading
import time
import uuid
from datetime import UTC, datetime
from pathlib import Path

from app.models import Coordinates, DeathMarker


class DeathMarkerService:
    def __init__(
        self,
        status_file: Path | None,
        markers_file: Path,
        tracker_file: Path,
        poll_interval_seconds: float = 1.0,
    ) -> None:
        self.status_file = status_file
        self.markers_file = markers_file
        self.tracker_file = tracker_file
        self.poll_interval_seconds = poll_interval_seconds
        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None
        self._markers = self._load_markers()
        self._tracker = self._load_tracker()

    def start(self) -> None:
        if self.status_file is None or self._thread is not None:
            return
        self._thread = threading.Thread(target=self._run, name="death-marker-tracker", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()
        if self._thread is not None:
            self._thread.join(timeout=2.0)
            self._thread = None

    def list_markers(self) -> list[DeathMarker]:
        with self._lock:
            self._markers = self._load_markers()
        self.ingest_status()
        with self._lock:
            return list(self._markers)

    def ingest_status(self) -> None:
        if self.status_file is None or not self.status_file.exists():
            return

        payload = json.loads(self.status_file.read_text(encoding="utf-8"))
        players = payload.get("players", [])
        now = datetime.now(UTC)

        with self._lock:
            next_tracker: dict[str, dict] = {}
            for player in players:
                name = str(player.get("name") or "").strip()
                x = player.get("x")
                y = player.get("y")
                z = player.get("z", 0)
                if not name or not isinstance(x, (int, float)) or not isinstance(y, (int, float)):
                    continue

                alive = bool(player.get("alive", True))
                previous = self._tracker.get(name)
                if previous and previous.get("alive", True) and not alive:
                    self._markers.insert(
                        0,
                        DeathMarker(
                            markerId=f"death-{uuid.uuid4().hex[:12]}",
                            playerName=name,
                            coordinates=Coordinates(x=float(x), y=float(y), z=float(z)),
                            detectedAt=now,
                        ),
                    )
                    self._markers = self._markers[:100]

                next_tracker[name] = {
                    "playerName": name,
                    "alive": alive,
                    "coordinates": {
                        "x": float(x),
                        "y": float(y),
                        "z": float(z) if isinstance(z, (int, float)) else 0.0,
                    },
                    "lastSeenAt": now.isoformat(),
                }

            self._tracker = next_tracker
            self._persist()

    def _run(self) -> None:
        while not self._stop_event.wait(self.poll_interval_seconds):
            try:
                self.ingest_status()
            except Exception:
                continue

    def _load_markers(self) -> list[DeathMarker]:
        if not self.markers_file.exists():
            return []
        raw = self.markers_file.read_text(encoding="utf-8").strip()
        if not raw:
            return []
        payload = json.loads(raw)
        return [DeathMarker.model_validate(entry) for entry in payload]

    def _load_tracker(self) -> dict[str, dict]:
        if not self.tracker_file.exists():
            return {}
        raw = self.tracker_file.read_text(encoding="utf-8").strip()
        if not raw:
            return {}
        return json.loads(raw)

    def _persist(self) -> None:
        self.markers_file.parent.mkdir(parents=True, exist_ok=True)
        self.tracker_file.parent.mkdir(parents=True, exist_ok=True)
        self.markers_file.write_text(
            json.dumps([marker.model_dump(mode="json", by_alias=True) for marker in self._markers], indent=2)
            + "\n",
            encoding="utf-8",
        )
        self.tracker_file.write_text(json.dumps(self._tracker, indent=2) + "\n", encoding="utf-8")
