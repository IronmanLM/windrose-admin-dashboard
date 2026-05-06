from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path


class PosthumousCacheService:
    def __init__(
        self,
        storage_file: Path,
        near_distance: float = 350.0,
        stale_age_seconds: int = 10,
        near_memory_seconds: int = 300,
    ) -> None:
        self.storage_file = storage_file
        self.near_distance = near_distance
        self.stale_age_seconds = stale_age_seconds
        self.near_memory_seconds = near_memory_seconds
        self.storage_file.parent.mkdir(parents=True, exist_ok=True)

    def process(self, containers: list[dict], players: list[dict]) -> list[dict]:
        state = self._load()
        hidden = state.setdefault("hidden", {})
        proximity = state.setdefault("proximity", {})
        now = datetime.now(UTC)
        now_ts = now.timestamp()
        visible: list[dict] = []
        changed = False

        for container in containers:
            full_name = str(container.get("fullName") or "").strip()
            if not full_name:
                continue
            if full_name in hidden:
                continue

            x = container.get("x")
            y = container.get("y")
            if not isinstance(x, (int, float)) or not isinstance(y, (int, float)):
                continue

            nearest_distance = self._nearest_player_distance(float(x), float(y), players)
            stale = bool(container.get("stale", False))
            stale_age = int(container.get("staleAgeSeconds") or 0)

            if nearest_distance is not None and nearest_distance <= self.near_distance and not stale:
                proximity[full_name] = {
                    "lastNearAt": now.isoformat(),
                    "distance": nearest_distance,
                }
                changed = True

            proximity_entry = proximity.get(full_name)
            last_near_ts = self._parse_ts(proximity_entry.get("lastNearAt")) if isinstance(proximity_entry, dict) else None
            near_recently = last_near_ts is not None and (now_ts - last_near_ts) <= self.near_memory_seconds
            near_now = nearest_distance is not None and nearest_distance <= self.near_distance

            if stale and stale_age >= self.stale_age_seconds and near_recently and near_now:
                hidden[full_name] = {
                    "reason": "auto_recovered",
                    "hiddenAt": now.isoformat(),
                    "name": str(container.get("name") or "Post-Mortem Cache"),
                    "x": float(x),
                    "y": float(y),
                    "z": float(container.get("z") or 0.0),
                }
                proximity.pop(full_name, None)
                changed = True
                continue

            visible.append(container)

        if changed:
            self._save(state)
        return visible

    def mark_recovered(self, full_name: str, reason: str = "manual_recovered") -> dict:
        full_name = full_name.strip()
        if not full_name:
            raise KeyError("Cache introuvable")

        state = self._load()
        hidden = state.setdefault("hidden", {})
        proximity = state.setdefault("proximity", {})
        now = datetime.now(UTC).isoformat()

        if full_name in hidden:
            return hidden[full_name]

        hidden[full_name] = {
            "reason": reason,
            "hiddenAt": now,
        }
        proximity.pop(full_name, None)
        self._save(state)
        return hidden[full_name]

    def _nearest_player_distance(self, x: float, y: float, players: list[dict]) -> float | None:
        nearest: float | None = None
        for player in players:
            px = player.get("x")
            py = player.get("y")
            if not isinstance(px, (int, float)) or not isinstance(py, (int, float)):
                continue
            dx = float(px) - x
            dy = float(py) - y
            dist = (dx * dx + dy * dy) ** 0.5
            if nearest is None or dist < nearest:
                nearest = dist
        return nearest

    def _load(self) -> dict:
        if not self.storage_file.exists():
            return {"hidden": {}, "proximity": {}}
        raw = self.storage_file.read_text(encoding="utf-8").strip()
        if not raw:
            return {"hidden": {}, "proximity": {}}
        payload = json.loads(raw)
        if not isinstance(payload, dict):
            return {"hidden": {}, "proximity": {}}
        payload.setdefault("hidden", {})
        payload.setdefault("proximity", {})
        return payload

    def _save(self, payload: dict) -> None:
        self.storage_file.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    def _parse_ts(self, value: str | None) -> float | None:
        if not value:
            return None
        try:
            return datetime.fromisoformat(value).timestamp()
        except ValueError:
            return None
