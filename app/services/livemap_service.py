from __future__ import annotations

import json
from pathlib import Path

from app.models import DeathMarker
from app.services.drop_log_service import DropPoint


class LiveMapService:
    def __init__(
        self,
        livemap_file: Path | None = None,
        pois_file: Path | None = None,
        posthumous_file: Path | None = None,
        death_marker_service=None,
        drop_log_service=None,
        posthumous_cache_service=None,
    ) -> None:
        self.livemap_file = livemap_file
        self.pois_file = pois_file
        self.posthumous_file = posthumous_file
        self.death_marker_service = death_marker_service
        self.drop_log_service = drop_log_service
        self.posthumous_cache_service = posthumous_cache_service

    def read_map(self) -> dict:
        livemap = self._load_json(self.livemap_file) if self.livemap_file else {}
        pois = self._load_json(self.pois_file) if self.pois_file else {}
        posthumous = self._load_json(self.posthumous_file) if self.posthumous_file else {}

        players = self._sanitize_points(livemap.get("players", []), kind="player")
        mobs = self._sanitize_points(livemap.get("mobs", []), kind="mob", limit=40)
        nodes = self._sanitize_points(livemap.get("nodes", []), kind="node", limit=120)
        poi_points = self._sanitize_pois(pois.get("pois", []), limit=80)
        tracked_deaths = self._sanitize_deaths(
            self.death_marker_service.list_markers() if self.death_marker_service is not None else []
        )
        posthumous_containers = posthumous.get("containers", [])
        if self.posthumous_cache_service is not None:
            posthumous_containers = self.posthumous_cache_service.process(posthumous_containers, players)
        posthumous_markers = self._sanitize_posthumous(posthumous_containers, limit=40)
        death_markers = posthumous_markers + tracked_deaths
        drops = self._sanitize_drops(
            self.drop_log_service.list_drops() if self.drop_log_service is not None else []
        )

        all_points = players + mobs + nodes + poi_points + death_markers + drops
        bounds = self._compute_bounds(all_points)

        return {
            "timestamp": livemap.get("timestamp"),
            "players": players,
            "mobs": mobs,
            "nodes": nodes,
            "pois": poi_points,
            "deathMarkers": death_markers,
            "drops": drops,
            "meta": {
                "playerCount": livemap.get("player_count", len(players)),
                "mobCount": livemap.get("mob_count", len(mobs)),
                "nodeCount": livemap.get("node_count", len(nodes)),
                "poiCount": pois.get("total_pois", len(poi_points)),
                "deathCount": len(death_markers),
                "dropCount": len(drops),
                "posthumousCount": len(posthumous_markers),
            },
            "bounds": bounds,
        }

    def _sanitize_points(self, points: list[dict], kind: str, limit: int | None = None) -> list[dict]:
        cleaned = []
        for point in points:
            x = point.get("x")
            y = point.get("y")
            z = point.get("z", 0)
            if not isinstance(x, (int, float)) or not isinstance(y, (int, float)):
                continue
            if x == 0 and y == 0:
                continue
            cleaned.append(
                {
                    "name": str(point.get("name", kind.title())),
                    "x": float(x),
                    "y": float(y),
                    "z": float(z) if isinstance(z, (int, float)) else 0.0,
                    "kind": kind,
                }
            )
            if limit is not None and len(cleaned) >= limit:
                break
        return cleaned

    def _sanitize_pois(self, pois: list[dict], limit: int = 80) -> list[dict]:
        cleaned = []
        for poi in pois:
            x = poi.get("x")
            y = poi.get("y")
            z = poi.get("z", 0)
            if not isinstance(x, (int, float)) or not isinstance(y, (int, float)):
                continue
            cleaned.append(
                {
                    "name": str(poi.get("class", poi.get("kind", "POI"))),
                    "x": float(x),
                    "y": float(y),
                    "z": float(z) if isinstance(z, (int, float)) else 0.0,
                    "kind": "poi",
                }
            )
            if len(cleaned) >= limit:
                break
        return cleaned

    def _sanitize_deaths(self, markers: list[DeathMarker], limit: int = 40) -> list[dict]:
        cleaned = []
        for marker in markers[:limit]:
            cleaned.append(
                {
                    "name": marker.player_name,
                    "x": float(marker.coordinates.x),
                    "y": float(marker.coordinates.y),
                    "z": float(marker.coordinates.z),
                    "kind": "death",
                    "detectedAt": marker.detected_at.isoformat(),
                }
            )
        return cleaned

    def _sanitize_drops(self, drops: list[DropPoint], limit: int = 80) -> list[dict]:
        cleaned = []
        for drop in drops[:limit]:
            cleaned.append(
                {
                    "name": f"{'Post-Mortem Cache' if drop.active else 'Recovered Cache'} {drop.drop_id[:6]}",
                    "x": float(drop.x),
                    "y": float(drop.y),
                    "z": float(drop.z),
                    "kind": "drop",
                    "active": drop.active,
                    "dropId": drop.drop_id,
                    "updatedAt": drop.updated_at.isoformat(),
                    "removedAt": drop.removed_at.isoformat() if drop.removed_at is not None else None,
                }
            )
        return cleaned

    def _sanitize_posthumous(self, containers: list[dict], limit: int = 40) -> list[dict]:
        cleaned = []
        for container in containers[:limit]:
            x = container.get("x")
            y = container.get("y")
            z = container.get("z", 0)
            if not isinstance(x, (int, float)) or not isinstance(y, (int, float)):
                continue
            cleaned.append(
                {
                    "name": str(container.get("name", "Post-Mortem Cache")),
                    "x": float(x),
                    "y": float(y),
                    "z": float(z) if isinstance(z, (int, float)) else 0.0,
                    "kind": "death",
                    "detectedAt": container.get("updatedAt"),
                    "source": "posthumous_container",
                    "fullName": container.get("fullName"),
                    "stale": bool(container.get("stale", False)),
                    "staleAgeSeconds": int(container.get("staleAgeSeconds") or 0),
                }
            )
        return cleaned

    def _compute_bounds(self, points: list[dict]) -> dict:
        if not points:
            return {"minX": 0, "maxX": 1, "minY": 0, "maxY": 1}
        xs = [point["x"] for point in points]
        ys = [point["y"] for point in points]
        min_x = min(xs)
        max_x = max(xs)
        min_y = min(ys)
        max_y = max(ys)
        pad_x = max(1.0, (max_x - min_x) * 0.08)
        pad_y = max(1.0, (max_y - min_y) * 0.08)
        return {
            "minX": min_x - pad_x,
            "maxX": max_x + pad_x,
            "minY": min_y - pad_y,
            "maxY": max_y + pad_y,
        }

    def _load_json(self, path: Path) -> dict:
        if not path.exists():
            return {}
        return json.loads(path.read_text(encoding="utf-8"))
