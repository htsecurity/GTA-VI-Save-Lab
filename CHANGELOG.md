# Changelog

All notable changes to GTA VI Save Lab are listed here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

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

[1.0.0]: https://github.com/htsecurity/GTA-VI-Save-Lab/compare/v0.2.0...v1.0.0
[0.2.0]: https://github.com/htsecurity/GTA-VI-Save-Lab/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/htsecurity/GTA-VI-Save-Lab/releases/tag/v0.1.0
