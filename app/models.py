from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class Coordinates(BaseModel):
    x: float
    y: float
    z: float


class Member(BaseModel):
    player_id: str = Field(alias="playerId")
    display_name: str = Field(alias="displayName")
    level: int
    online: bool
    zone: str
    coordinates: Coordinates
    last_seen_at: datetime = Field(alias="lastSeenAt")


class CharacterStats(BaseModel):
    health: int
    stamina: int
    mana: int
    strength: int
    agility: int
    intelligence: int


class CharacterProfile(BaseModel):
    player_id: str = Field(alias="playerId")
    display_name: str = Field(alias="displayName")
    clan_role: str = Field(alias="clanRole")
    stats: CharacterStats
    coordinates: Coordinates


class CharacterPatch(BaseModel):
    health: int | None = None
    stamina: int | None = None
    mana: int | None = None
    strength: int | None = None
    agility: int | None = None
    intelligence: int | None = None


class TeleportToCoordinatesRequest(BaseModel):
    player_id: str = Field(alias="playerId")
    coordinates: Coordinates


class TeleportToPlayerRequest(BaseModel):
    player_id: str = Field(alias="playerId")
    target_player_id: str = Field(alias="targetPlayerId")


class AdminCommandResult(BaseModel):
    status: Literal["queued", "executed", "unsupported"]
    command_id: str = Field(alias="commandId")
    detail: str


class LogEntry(BaseModel):
    timestamp: datetime
    level: str
    source: str
    message: str


class SavedLocation(BaseModel):
    location_id: str = Field(alias="locationId")
    name: str
    notes: str = ""
    coordinates: Coordinates
    created_at: datetime = Field(alias="createdAt")
    updated_at: datetime = Field(alias="updatedAt")


class SavedLocationCreate(BaseModel):
    name: str
    notes: str = ""
    coordinates: Coordinates


class DeathMarker(BaseModel):
    marker_id: str = Field(alias="markerId")
    player_name: str = Field(alias="playerName")
    coordinates: Coordinates
    detected_at: datetime = Field(alias="detectedAt")
    source: str = "alive_transition"


class PosthumousRecoverRequest(BaseModel):
    full_name: str = Field(alias="fullName")
