from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from app.models import SavedLocation, SavedLocationCreate


class AddressBookService:
    def __init__(self, storage_file: Path) -> None:
        self.storage_file = storage_file
        self.storage_file.parent.mkdir(parents=True, exist_ok=True)

    def list_locations(self) -> list[SavedLocation]:
        payload = self._load()
        locations = [SavedLocation.model_validate(item) for item in payload]
        return sorted(locations, key=lambda item: item.updated_at, reverse=True)

    def create_location(self, entry: SavedLocationCreate) -> SavedLocation:
        payload = self._load()
        now = datetime.now(UTC).isoformat()
        saved = {
            "locationId": str(uuid4()),
            "name": entry.name.strip(),
            "notes": entry.notes.strip(),
            "coordinates": entry.coordinates.model_dump(),
            "createdAt": now,
            "updatedAt": now,
        }
        payload.append(saved)
        self._save(payload)
        return SavedLocation.model_validate(saved)

    def delete_location(self, location_id: str) -> None:
        payload = self._load()
        next_payload = [item for item in payload if item.get("locationId") != location_id]
        if len(next_payload) == len(payload):
            raise KeyError(f"Position introuvable: {location_id}")
        self._save(next_payload)

    def _load(self) -> list[dict]:
        if not self.storage_file.exists():
            return []
        return json.loads(self.storage_file.read_text(encoding="utf-8"))

    def _save(self, payload: list[dict]) -> None:
        self.storage_file.write_text(json.dumps(payload, indent=2), encoding="utf-8")
