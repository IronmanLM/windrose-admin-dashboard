#!/usr/bin/env python3
"""Extract item/runtime references from a Windrose Save Hub RocksDB folder.

This does not parse RocksDB records structurally yet. It extracts readable
asset references from SST/LOG files and groups them into categories useful for
future spawn/loot tooling.
"""

from __future__ import annotations

import argparse
import datetime as dt
import glob
import json
import pathlib
import re
import subprocess
from collections import Counter, defaultdict


DEFAULT_SOURCE = pathlib.Path(
    "/mnt/d/download/WSE Save Hub-209-b22851825-1777257411/"
    "F47F0F493FB54056CBB4616B18817C2B"
)
DEFAULT_OUTPUT = pathlib.Path(__file__).resolve().parent.parent / "data" / "reference"

ASSET_PATTERNS = {
    "inventory_items": r"/R5BusinessRules/InventoryItems/[^\s\x00]+",
    "loot_tables": r"/R5BusinessRules/LootTables/[^\s\x00]+",
    "building_assets": r"/Game/Gameplay/Building/[^\s\x00]+",
    "scenario_assets": r"/Game/Gameplay/Scenario/[^\s\x00]+",
}


def read_strings(source_dir: pathlib.Path) -> str:
    files = sorted(glob.glob(str(source_dir / "*.sst")))
    files.append(str(source_dir / "LOG"))
    return subprocess.check_output(
        ["strings", "-n", "8", *files],
        text=True,
        errors="ignore",
    )


def normalize_item(asset_path: str) -> dict[str, str]:
    rel = asset_path.removeprefix("/R5BusinessRules/InventoryItems/")
    segments = rel.split("/")
    top_category = segments[0] if segments else ""
    subcategory = "/".join(segments[:2]) if len(segments) > 2 else top_category
    asset_name = asset_path.rsplit("/", 1)[-1]
    short_name = asset_name.split(".", 1)[0]
    return {
        "asset_path": asset_path,
        "top_category": top_category,
        "subcategory": subcategory,
        "asset_name": asset_name,
        "short_name": short_name,
    }


def collect_assets(text: str) -> dict[str, list[str]]:
    collected: dict[str, list[str]] = {}
    for key, pattern in ASSET_PATTERNS.items():
        collected[key] = sorted(set(re.findall(pattern, text)))
    return collected


def build_catalog(source_dir: pathlib.Path, text: str) -> dict:
    assets = collect_assets(text)
    inventory_items = [normalize_item(path) for path in assets["inventory_items"]]

    top_category_counts = Counter(item["top_category"] for item in inventory_items)
    subcategory_counts = Counter(item["subcategory"] for item in inventory_items)

    spawn_candidates = {
        "resources": [
            item
            for item in inventory_items
            if item["subcategory"] == "DefaultItems/Resource"
        ],
        "weapons": [
            item
            for item in inventory_items
            if item["subcategory"] == "Equipments/Weapon"
        ],
        "armor": [
            item
            for item in inventory_items
            if item["subcategory"] == "Equipments/Armor"
        ],
        "jewelry": [
            item
            for item in inventory_items
            if item["subcategory"] == "Equipments/Jewelry"
        ],
        "tools": [
            item
            for item in inventory_items
            if item["subcategory"] == "Equipments/Tool"
        ],
        "food": [
            item
            for item in inventory_items
            if item["subcategory"] == "Consumables/Food"
        ],
        "alchemy": [
            item
            for item in inventory_items
            if item["subcategory"] == "Consumables/Alchemy"
        ],
        "trade_goods": [
            item
            for item in inventory_items
            if item["subcategory"] == "Consumables/SeaTrade"
        ],
        "ship_items": [
            item
            for item in inventory_items
            if item["top_category"] == "Ship"
        ],
        "ammo": [
            item
            for item in inventory_items
            if item["top_category"] == "Ammo"
        ],
    }

    return {
        "generated_at": dt.datetime.now(dt.UTC).isoformat(),
        "source_dir": str(source_dir),
        "world_id": source_dir.name,
        "counts": {
            "inventory_items": len(inventory_items),
            "loot_tables": len(assets["loot_tables"]),
            "building_assets": len(assets["building_assets"]),
            "scenario_assets": len(assets["scenario_assets"]),
        },
        "top_category_counts": dict(sorted(top_category_counts.items())),
        "subcategory_counts": dict(sorted(subcategory_counts.items())),
        "inventory_items": inventory_items,
        "loot_tables": assets["loot_tables"],
        "building_assets": assets["building_assets"],
        "scenario_assets": assets["scenario_assets"],
        "spawn_candidates": spawn_candidates,
    }


def build_summary(catalog: dict) -> dict:
    sample_limit = 20
    sample_groups = {}
    for key, values in catalog["spawn_candidates"].items():
        sample_groups[key] = [item["asset_path"] for item in values[:sample_limit]]
    return {
        "generated_at": catalog["generated_at"],
        "source_dir": catalog["source_dir"],
        "world_id": catalog["world_id"],
        "counts": catalog["counts"],
        "top_category_counts": catalog["top_category_counts"],
        "subcategory_counts": catalog["subcategory_counts"],
        "sample_groups": sample_groups,
        "loot_tables": catalog["loot_tables"],
        "building_assets_sample": catalog["building_assets"][:20],
        "scenario_assets_sample": catalog["scenario_assets"][:20],
    }


def write_json(path: pathlib.Path, data: dict) -> None:
    path.write_text(json.dumps(data, indent=2, ensure_ascii=True) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=pathlib.Path, default=DEFAULT_SOURCE)
    parser.add_argument("--output-dir", type=pathlib.Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()

    text = read_strings(args.source)
    catalog = build_catalog(args.source, text)
    summary = build_summary(catalog)

    args.output_dir.mkdir(parents=True, exist_ok=True)
    write_json(args.output_dir / "save_hub_catalog.json", catalog)
    write_json(args.output_dir / "save_hub_summary.json", summary)


if __name__ == "__main__":
    main()
