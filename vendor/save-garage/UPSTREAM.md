# Vendored Save Garage engine

Based on Save Garage by NotHGM (https://github.com/NotHGM/save-garage)

- Upstream: https://github.com/NotHGM/save-garage
- Tag: `v1.36.2`
- Commit: `7c4d01b421b4ed39a26c8929ee87b15729e70075`
- Copied: 2026-11-30, from a local clone of that tag
- Licence: GNU GPL v3 with the additional terms (section 7) in [NOTICE](NOTICE); see [LICENSE](LICENSE) and
  [CREDITS.md](CREDITS.md). Save Garage includes work by CoreyLyu76 (gta6-save-editor, the money editor in
  `engine/money.py`) and EizoVoid (GTA-VI-61-CheatCodes-Unlocker, the cheat mapping in `engine/cheatdata.py`).

GTA VI Save Lab is a modified version of Save Garage, not the official one, and is not made, checked, supported or
endorsed by NotHGM.

## What was copied

A subset of upstream: `NOTICE`, `LICENSE` and `CREDITS.md` from the repository root, and the engine modules below,
which are every module in upstream `engine/` reachable by `import` from `engine_loader.MAIN_MODULES`
(found with `scripts/lock_engine.py`). Nothing outside upstream `engine/` is reachable: the modules import only each
other and the Python standard library.

## Modifications

No files modified. Every file here is byte-for-byte identical to the tag above. `engine-sha256.json` at the repository
root records the SHA-256 of each module, and the editor refuses to run a module whose hash differs.

## Modules

- `engine/activities.py`
- `engine/activities2.py`
- `engine/challenges.py`
- `engine/cheatdata.py`
- `engine/checklist.py`
- `engine/collectibles2.py`
- `engine/compendium.py`
- `engine/completiondata.py`
- `engine/discovery.py`
- `engine/featurelib.py`
- `engine/fencing.py`
- `engine/fog.py`
- `engine/fogdata.py`
- `engine/gamelabels.py`
- `engine/gangs.py`
- `engine/growth.py`
- `engine/gundata.py`
- `engine/guns.py`
- `engine/gyms.py`
- `engine/hashnames.py`
- `engine/hoops.py`
- `engine/itemnames.py`
- `engine/jsonedit.py`
- `engine/levels.py`
- `engine/meanings.py`
- `engine/money.py`
- `engine/player.py`
- `engine/robberies.py`
- `engine/savebrowse.py`
- `engine/savedit.py`
- `engine/savekeys.py`
- `engine/statnames.py`
- `engine/tasks.py`
- `engine/textlabels.py`
- `engine/vehicles_compendium.py`
- `engine/world.py`

## Updating

Copy the new tag's reachable modules over `engine/`, run `python3 scripts/lock_engine.py vendor/save-garage/engine`,
update this file and `ENGINE_VERSION` in `engine_loader.py`, and run the tests.
