# Changelog

All notable changes to GTA VI Save Lab are listed here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.1.0] - 2026-12-07

Saved outfits, the bank's real limit from your BuckMe tier, and the Save Garage v1.54.0 engine.

### Added

- **Outfits** tab: saved outfits for Lucía and Jason. It offers only the ready-made outfits Save Garage marks tested on a PS5 (29 for Lucía, 8 for Jason), not a garment editor. Adding an outfit into an empty slot is Tested; removing an outfit, adding into a slot the game emptied, and replacing an outfit are Experimental. Save Lab picks each slot itself, refuses adds beyond the free room (up to the 10 slots the game lists), and reads every slot back. An outfit whose add would also change the game's unlock lists on that save isn't offered yet, and the tab says why.
- **Money**: a line under the bank names its BuckMe tier and the tier limits (Standard $15,000 · Silver $100,000 · Gold $500,000 · Black $2,000,000). A bank already above its tier's limit is shown with its real balance and a note; editing it is Experimental.
- **Characters**: a warning when a character's strength or body value is out of step (for example after Save Lab 1.0's Max out attributes). Max out attributes in 1.1 repairs it (Experimental: not tested on a PS5 yet).
- **After you save**: Show in folder, a link to the README's steps for loading the copy on a PS5 (in the interface language), "Did it work on your PS5? Tell us" (an issue form), and a plain line asking for a star.
- **About**: the app version, and links to GitHub, Check for updates (opens the latest release in the browser), Report a problem, the source code and Save Garage's support page. Every external link passes a strict allowlist; Save Lab has no network code of its own.
- **Completion**: a hint that Other activities also unlocks the arcade games, race series and drone venues in the game's menus.
- The `inspect` report gains `outfits` and `limits` (the criminal profile and health ranges).
- Clear English and Spanish messages for the engine's new refusals: an edit that would lose a weapon, a full inventory, an autosave result too big for the game, and others.
- CI: `--smoke` now loads the editing engine on every system. On Windows, CI installs the setup exe silently and starts the installed app and the portable exe from a non-ASCII folder.
- A test that no vendored engine module imports a network, process or native-code module.

### Changed

- The editing engine is Save Garage v1.54.0 (88 modules, vendored unchanged and SHA-256-locked), with its new NOTICE and credits. The 1.54.0 completion parts tasks, gangs and side missions are not offered.
- The bank goes up to your BuckMe tier's limit; savings and cash go up to the game's limit. The extra-stacks switch is now "Allow extra stacks past your BuckMe tier's limit" (still Experimental, off by default).
- Cheats: the 62 cheats the engine knows, Super Jump included (still Experimental). On a save whose cheat table the engine doesn't recognise, cheats are not available and every other edit still works.
- The criminal profile range is −100 to 4, as in the engine.
- **Fill armour** gives the vest each character already owns its full armour; it doesn't put the vest on, so wear it from a wardrobe in the game.
- An autosave result larger than the game can read is refused, with a pointer to a manual save.
- Tested labels now cite the Save Garage v1.54.0 notes. Meditation and fencing stay Tested because v1.54.0 writes the same bytes for them as v1.36.2.
- The credits link the attribution line and Save Garage's support page, as its NOTICE asks.
- Windows: verified in CI on Windows: installs, starts and loads the editing engine. Not yet tried by hand.

### Fixed

- **Max out attributes** (and `--max-attributes`) wrote Jason's strength one level above the game's top level for him. It now stops at that level (level 4).
- The bank's max stopped at about $223,844, because engine 1.36.2 didn't know all of BuckMe's money boxes. It now reaches the tier's limit, up to $2,000,000.
- Upstream fixes now included: a cash edit changes only that character's cash stat; the file padding that made some slots unreadable on a PS5; strength edits keep the body value in step.
- A save whose temporary file can't be removed after the copy is written is no longer reported as failed.

## [1.0.0] - 2026-11-30

The first desktop release: download, open a decrypted story save and edit it, with nothing else to install.

### Added

- Desktop app for macOS, Windows and Linux (Electron) with its own bundled Python 3.12 and the Save Garage 1.36.2 engine. It runs only what it bundles and looks nothing up on the system `PATH`. macOS on Apple Silicon is supported; Windows, Linux and Intel macOS builds are beta: built in CI, where the unpacked Windows and Linux apps also pass a start-up smoke test (the downloadable installers and the AppImage are not started there).
- Editor interface in English and Spanish. It follows the system language, falls back to English, and remembers the last choice.
- Every edit carries a **Tested** or **Experimental** label. Tested means seen working in game or confirmed in the Save Garage 1.36.2 notes (the Status column of "What you can change" in its README and the notes below it). A control that changes several things carries the label of its riskiest part.
- **Money**: the bank account, Family Savings and each character's cash, up to what the game lets you spend. Save Garage's extra stacks above that limit sit behind an Experimental switch that is off by default. A balance of 0 isn't stored in the save, and the Money tab explains this.
- **Completion**: the 100% figure before and after, worked out on a copy in memory, and the parts to complete. Gyms, Discovery, Activities (meditation) and Fencing are Tested; the other parts are Experimental.
- **Stats**: search and browse every stat in the save, with raw edits behind an Experimental "Advanced" switch.
- **Characters**: capacity bars, levels, skills, criminal profile, health and armour for Jason and Lucía (Experimental; the four capacity bars on their own are tested). Health applies to the active character.
- **Cheats**: unlock all 61 cheats the engine knows, or pick them one by one, with an option to use them before the ending (Experimental until confirmed in game). Using a cheat in game turns off saving and trophies for that session; Super Jump has no unlock ID yet.
- A JSON-RPC service over stdio (`savelab/service.py`) that the app talks to: `hello`, `setLanguage`, `open`, `inspect`, `preview`, `save` and `stats`.
- Clear refusals: a file that isn't a decrypted story save (an encrypted `sdimg_` container, an undecoded ASAV file or anything else) offers nothing to edit. An output name that already exists, matches the input, or sits in a folder Save Lab can't write to is refused before anything is written.
- A section the engine can't read in an early-story save shows "Not available for this save" while the rest keeps working.
- Portable command-line package (`GTA-VI-Save-Lab-cli-portable.zip`) attached to each release.
- README screenshots made from made-up data (`scripts/readme_screenshots.mjs`), `RUN.md`, `CONTRIBUTING.md` and a bug report template.

### Changed

- The command line speaks English by default; `--lang es` selects Spanish.
- The Save Garage 1.36.2 engine is vendored unchanged in `vendor/save-garage` with its NOTICE, credits and provenance, so `--engine` is no longer needed. The editor still checks the SHA-256 of each engine module it runs.
- The editor code moved into the `savelab` package; `save_lab.py` is now a thin command line over it.
- The README is English first, with a matching Spanish README.

## [0.2.0] - 2026-11-29

### Added

- English and Spanish for the command line: `--lang en` or `--lang es`, before or after `inspect` or `edit`. Spanish stayed the default.
- English and Spanish guides.

### Changed

- Command options, JSON keys and preset syntax stay the same in both languages.

## [0.1.0] - 2026-11-29

### Added

- Portable command-line editor for decrypted GTA VI story saves (Python 3.10 or later on Windows, Linux and macOS), run against a separately downloaded copy of the Save Garage v1.36.2 source with `--engine`.
- `inspect` reports health, capacities, levels, criminal profile scores, the file hash and cheats (`--list-cheats` for names, IDs and requirements).
- `edit` unlocks all 61 known cheats or selected ones, maxes attributes, sets each character's criminal profile and the active character's health, and refills armour. It writes a new file and verifies the values written.
- Reusable JSON configuration (`examples/`).

[1.1.0]: https://github.com/htsecurity/GTA-VI-Save-Lab/compare/v1.0.0...v1.1.0
[1.0.0]: https://github.com/htsecurity/GTA-VI-Save-Lab/compare/v0.2.0...v1.0.0
[0.2.0]: https://github.com/htsecurity/GTA-VI-Save-Lab/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/htsecurity/GTA-VI-Save-Lab/releases/tag/v0.1.0
