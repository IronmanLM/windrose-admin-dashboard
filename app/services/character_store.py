from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Protocol

from app.models import CharacterPatch, CharacterProfile, Member


class CharacterStore(Protocol):
    def list_members(self) -> list[Member]:
        ...

    def get_character(self, player_id: str) -> CharacterProfile:
        ...

    def update_character(self, player_id: str, patch: CharacterPatch) -> CharacterProfile:
        ...


class JsonCharacterStore:
    def __init__(self, data_dir: Path) -> None:
        self.members_path = data_dir / "mock_members.json"
        self.characters_path = data_dir / "mock_characters.json"

    def list_members(self) -> list[Member]:
        payload = json.loads(self.members_path.read_text(encoding="utf-8"))
        return [Member.model_validate(item) for item in payload]

    def get_character(self, player_id: str) -> CharacterProfile:
        payload = self._load_characters()
        try:
            raw_profile = payload[player_id]
        except KeyError as exc:
            raise KeyError(f"Personnage introuvable: {player_id}") from exc
        return CharacterProfile.model_validate(raw_profile)

    def update_character(self, player_id: str, patch: CharacterPatch) -> CharacterProfile:
        payload = self._load_characters()
        try:
            raw_profile = payload[player_id]
        except KeyError as exc:
            raise KeyError(f"Personnage introuvable: {player_id}") from exc

        raw_stats = raw_profile["stats"]
        for field_name, value in patch.model_dump(exclude_none=True).items():
            raw_stats[field_name] = value

        payload[player_id] = raw_profile
        self.characters_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        return CharacterProfile.model_validate(raw_profile)

    def _load_characters(self) -> dict[str, dict]:
        return json.loads(self.characters_path.read_text(encoding="utf-8"))


class RocksDbCharacterStore:
    def __init__(self, data_dir: Path) -> None:
        self.data_dir = data_dir

    def list_members(self) -> list[Member]:
        raise NotImplementedError("Adaptateur RocksDB a brancher pendant la phase 2.")

    def get_character(self, player_id: str) -> CharacterProfile:
        raise NotImplementedError("Adaptateur RocksDB a brancher pendant la phase 2.")

    def update_character(self, player_id: str, patch: CharacterPatch) -> CharacterProfile:
        raise NotImplementedError("Adaptateur RocksDB a brancher pendant la phase 2.")


class WindrosePlusCharacterStore:
    def __init__(self, status_file: Path, cache_file: Path) -> None:
        self.status_file = status_file
        self.cache_file = cache_file
        self.cache_file.parent.mkdir(parents=True, exist_ok=True)

    def list_members(self) -> list[Member]:
        status = self._load_status()
        cache = self._load_cache()
        timestamp = datetime.fromtimestamp(status.get("timestamp", datetime.now(UTC).timestamp()), tz=UTC)
        live_members = []

        for player in status.get("players", []):
            player_id = str(player.get("name", "")).strip()
            if not player_id:
                continue

            cached = cache.get(player_id, {})
            live_members.append(
                Member.model_validate(
                    {
                        "playerId": player_id,
                        "displayName": player_id,
                        "level": cached.get("level", 0),
                        "online": True,
                        "zone": cached.get("zone", "Mer ouverte"),
                        "coordinates": {
                            "x": player.get("x", 0),
                            "y": player.get("y", 0),
                            "z": player.get("z", 0),
                        },
                        "lastSeenAt": timestamp.isoformat(),
                    }
                )
            )

        live_ids = {member.player_id for member in live_members}
        offline_members = []
        for player_id, cached in cache.items():
            if player_id in live_ids:
                continue
            offline_members.append(
                Member.model_validate(
                    {
                        "playerId": player_id,
                        "displayName": cached.get("displayName", player_id),
                        "level": cached.get("level", 0),
                        "online": False,
                        "zone": cached.get("zone", "Hors ligne"),
                        "coordinates": cached.get("coordinates", {"x": 0, "y": 0, "z": 0}),
                        "lastSeenAt": cached.get("lastSeenAt", datetime.now(UTC).isoformat()),
                    }
                )
            )

        return live_members + offline_members

    def get_character(self, player_id: str) -> CharacterProfile:
        cache = self._load_cache()
        cached = cache.get(player_id, {})
        current_member = next((member for member in self.list_members() if member.player_id == player_id), None)

        if current_member is None and not cached:
            raise KeyError(f"Personnage introuvable: {player_id}")

        coordinates = (
            current_member.coordinates.model_dump()
            if current_member is not None
            else cached.get("coordinates", {"x": 0, "y": 0, "z": 0})
        )

        profile = {
            "playerId": player_id,
            "displayName": cached.get("displayName", current_member.display_name if current_member else player_id),
            "clanRole": cached.get("clanRole", "Crew"),
            "stats": cached.get(
                "stats",
                {
                    "health": 100,
                    "stamina": 100,
                    "mana": 100,
                    "strength": 10,
                    "agility": 10,
                    "intelligence": 10,
                },
            ),
            "coordinates": coordinates,
        }
        return CharacterProfile.model_validate(profile)

    def update_character(self, player_id: str, patch: CharacterPatch) -> CharacterProfile:
        cache = self._load_cache()
        current_profile = self.get_character(player_id).model_dump(by_alias=True)

        for field_name, value in patch.model_dump(exclude_none=True).items():
            current_profile["stats"][field_name] = value

        member = next((item for item in self.list_members() if item.player_id == player_id), None)
        cache[player_id] = {
            **current_profile,
            "level": cache.get(player_id, {}).get("level", member.level if member else 0),
            "zone": cache.get(player_id, {}).get("zone", member.zone if member else "Mer ouverte"),
            "lastSeenAt": datetime.now(UTC).isoformat(),
        }
        self.cache_file.write_text(json.dumps(cache, indent=2), encoding="utf-8")
        return CharacterProfile.model_validate(current_profile)

    def _load_status(self) -> dict:
        return json.loads(self.status_file.read_text(encoding="utf-8"))

    def _load_cache(self) -> dict[str, dict]:
        if not self.cache_file.exists():
            return {}
        return json.loads(self.cache_file.read_text(encoding="utf-8"))
