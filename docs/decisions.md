# Decisions

- 2026-12-07: 1.1 vendors Save Garage v1.54.0. Its reachable closure is 88 modules, all stdlib-only with no network imports. `teleport.py` and `standout.py` name `ui/` data files that Save Lab never calls, so those files are not vendored.
- 2026-12-07: Only `outfits` joins MAIN_MODULES. The 1.54.0 completion parts tasks, gangs and sidemissions are not offered in 1.1.
- 2026-12-07: Gyms, Discoveries, Meditation and Fencing stay Tested. On 13 temp copies of real saves, the 1.54.0 engine writes the same section bytes as 1.36.2 for these parts. Only the trailing zero padding differs, and upstream changed that on purpose because the old padding made some slots unreadable on a PS5.
- 2026-12-07: Full armour accepts a vest that reads back as `stored`. That is what a v1.54.0 `vest` write gives, and it is the ordinary state in game-written saves. Save Lab never sends `wearVest`.
- 2026-12-07: Max out attributes writes each character's own top level (Jason's strength 3). On the save 1.0 maxed out, this one write also repaired both characters' body values (checked on a temp copy), so 1.1 has no separate repair control.
- 2026-12-07: Saved outfits: adding a tested outfit into a truly empty slot is Tested, per upstream's notes ("PS5-tested for both: the game lists them and they can be worn"). Removing an outfit, and adding into a leftover or just-cleared slot, are Experimental. Save Lab places every add explicitly, refuses adds beyond the room, and reads every slot back, because the engine skips adds that don't fit without an error.
- 2026-12-07: An autosave result larger than AUTOSAVE_MAX is refused, as upstream's app does.
