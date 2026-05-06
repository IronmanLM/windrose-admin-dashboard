from __future__ import annotations

import json
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.models import (
    CharacterPatch,
    PosthumousRecoverRequest,
    SavedLocationCreate,
    TeleportToCoordinatesRequest,
    TeleportToPlayerRequest,
)
from app.services.address_book import AddressBookService
from app.services.character_store import (
    JsonCharacterStore,
    RocksDbCharacterStore,
    WindrosePlusCharacterStore,
)
from app.services.death_marker_service import DeathMarkerService
from app.services.drop_log_service import DropLogService
from app.services.game_gateway import MockGameAdminGateway, QueueFileGameAdminGateway
from app.services.game_gateway import WindrosePlusRconGateway
from app.services.log_service import LogService
from app.services.livemap_service import LiveMapService
from app.services.member_service import MemberService
from app.services.posthumous_cache_service import PosthumousCacheService


BASE_DIR = Path(__file__).resolve().parent.parent
WEB_DIR = BASE_DIR / "web"
REFERENCE_DIR = BASE_DIR / "data" / "reference"
CATEGORY_LABELS = {
    "resources": "Ressources",
    "food": "Nourriture",
    "alchemy": "Alchimie",
    "weapons": "Armes",
    "armor": "Armures",
    "jewelry": "Bijoux",
    "tools": "Outils",
    "ship_items": "Navire",
    "ammo": "Munitions",
    "trade_goods": "Commerce",
}


def _resolve_windrose_rcon_password() -> str | None:
    if settings.windrose_plus_config_file and settings.windrose_plus_config_file.exists():
        try:
            payload = json.loads(settings.windrose_plus_config_file.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            payload = None
        if isinstance(payload, dict):
            rcon = payload.get("rcon")
            if isinstance(rcon, dict):
                password = rcon.get("password")
                if isinstance(password, str) and password:
                    return password
    return settings.windrose_rcon_password


rcon_password = _resolve_windrose_rcon_password()

if settings.windrose_status_file is not None:
    character_store = WindrosePlusCharacterStore(
        settings.windrose_status_file,
        settings.character_cache_file,
    )
elif settings.use_mock_data:
    character_store = JsonCharacterStore(settings.data_dir)
else:
    character_store = RocksDbCharacterStore(settings.data_dir)

if settings.windrose_rcon_spool_dir is not None and rcon_password:
    game_gateway = WindrosePlusRconGateway(
        settings.windrose_rcon_spool_dir,
        rcon_password,
    )
else:
    game_gateway = (
        QueueFileGameAdminGateway(settings.command_queue)
        if settings.command_queue is not None
        else MockGameAdminGateway()
    )

member_service = MemberService(character_store)
log_service = LogService(settings.data_dir, settings.log_file, settings.windrose_logs_dir)
address_book_service = AddressBookService(settings.address_book_file)
death_marker_service = DeathMarkerService(
    settings.windrose_status_file,
    settings.death_markers_file,
    settings.player_tracker_file,
)
drop_log_service = DropLogService(settings.windrose_r5_log_file)
posthumous_cache_service = PosthumousCacheService(settings.posthumous_state_file)
livemap_service = LiveMapService(
    settings.windrose_livemap_file,
    settings.windrose_pois_file,
    posthumous_file=settings.windrose_posthumous_file,
    death_marker_service=death_marker_service,
    drop_log_service=drop_log_service,
    posthumous_cache_service=posthumous_cache_service,
)

app = FastAPI(title="Windrose Admin Dashboard", version="0.1.0")
app.mount("/static", StaticFiles(directory=WEB_DIR), name="static")


@app.on_event("startup")
def startup() -> None:
    death_marker_service.start()


@app.on_event("shutdown")
def shutdown() -> None:
    death_marker_service.stop()


@app.get("/api/health")
def health() -> dict[str, bool]:
    return {"ok": True}


@app.get("/api/members")
def list_members():
    return [member.model_dump(by_alias=True) for member in member_service.list_members()]


@app.get("/api/characters/{player_id}")
def get_character(player_id: str):
    try:
        profile = member_service.get_character(player_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return profile.model_dump(by_alias=True)


@app.patch("/api/characters/{player_id}")
def patch_character(player_id: str, payload: CharacterPatch):
    try:
        profile = member_service.update_character(player_id, payload)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return profile.model_dump(by_alias=True)


@app.post("/api/teleports/to-coordinates")
def teleport_to_coordinates(payload: TeleportToCoordinatesRequest):
    result = game_gateway.teleport_to_coordinates(payload.player_id, payload.coordinates)
    return result.model_dump(by_alias=True)


@app.post("/api/teleports/to-player")
def teleport_to_player(payload: TeleportToPlayerRequest):
    try:
        target_profile = member_service.get_character(payload.target_player_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    result = game_gateway.teleport_to_coordinates(payload.player_id, target_profile.coordinates)
    return result.model_dump(by_alias=True)


@app.get("/api/logs")
def get_logs(limit: int = Query(default=100, ge=1, le=500)):
    return [entry.model_dump() for entry in log_service.read_logs(limit)]


@app.get("/api/locations")
def list_locations():
    return [entry.model_dump(by_alias=True) for entry in address_book_service.list_locations()]


@app.post("/api/locations")
def create_location(payload: SavedLocationCreate):
    entry = address_book_service.create_location(payload)
    return entry.model_dump(by_alias=True)


@app.delete("/api/locations/{location_id}", status_code=204)
def delete_location(location_id: str):
    try:
        address_book_service.delete_location(location_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return None


@app.get("/api/livemap")
def get_livemap():
    return livemap_service.read_map()


@app.get("/api/death-markers")
def get_death_markers():
    return [entry.model_dump(by_alias=True) for entry in death_marker_service.list_markers()]


@app.post("/api/posthumous/recover")
def recover_posthumous_cache(payload: PosthumousRecoverRequest):
    try:
        result = posthumous_cache_service.mark_recovered(payload.full_name)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {
        "ok": True,
        "fullName": payload.full_name,
        "reason": result.get("reason", "manual_recovered"),
    }


@app.get("/api/items/catalog")
def get_item_catalog():
    catalog_path = REFERENCE_DIR / "save_hub_catalog.json"
    if not catalog_path.exists():
        raise HTTPException(status_code=404, detail="Catalogue d'objets introuvable")

    catalog = json.loads(catalog_path.read_text())
    categories = []
    for key, label in CATEGORY_LABELS.items():
        items = catalog.get("spawn_candidates", {}).get(key, [])
        categories.append(
            {
                "key": key,
                "label": label,
                "count": len(items),
                "items": items,
            }
        )

    return {
        "generatedAt": catalog.get("generated_at"),
        "counts": catalog.get("counts", {}),
        "categories": categories,
    }


@app.get("/")
def root() -> FileResponse:
    return FileResponse(WEB_DIR / "index.html")
