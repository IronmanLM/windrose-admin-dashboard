# Spawn And Loot Catalog Prep

This note explains how the bundled reference catalog can be used to prepare a
future spawn / loot feature for Windrose.

## What This Repository Includes

- `data/reference/save_hub_catalog.json`
- `data/reference/save_hub_summary.json`
- `tools/extract_wse_save_hub_catalog.py`

These files are intended as a searchable reference layer for:

- item pickers
- category filters
- future loot presets
- future spawn tooling

## Current Extraction Method

The extractor does not yet parse `RocksDB` records structurally. It scans the
readable strings contained in RocksDB `.sst` files and groups Unreal asset
references into useful categories.

## Main Categories

- resources
- food
- alchemy
- weapons
- armor
- jewelry
- tools
- ship items
- ammo
- trade goods

## Example Runtime Asset Paths

- `/R5BusinessRules/InventoryItems/DefaultItems/Resource/DA_DID_Resource_MeatBird_T01.DA_DID_Resource_MeatBird_T01`
- `/R5BusinessRules/InventoryItems/Consumables/Alchemy/DA_CID_Alchemy_Potion_Healing_T01.DA_CID_Alchemy_Potion_Healing_T01`
- `/R5BusinessRules/LootTables/Chests/CoastJungleDeadmanChest/DA_LT_Chest_CJ_DeadmanChest_01.DA_LT_Chest_CJ_DeadmanChest_01`

## Suggested Workflow

1. Use the catalog to drive the dashboard UI first.
2. Build item search and category filters.
3. Validate the real runtime or save-path needed to inject items safely.
4. Only then connect the UI to a live server-side spawn action.

## Important Limitation

The catalog is enough to prepare the UI and data model, but it is not by itself
proof of the correct live write path for spawning or injecting loot.
