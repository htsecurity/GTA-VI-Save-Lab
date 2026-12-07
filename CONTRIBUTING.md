# Contributing to GTA VI Save Lab

Thanks for helping. Bug reports, fixes and translations are welcome.

## Setup

Follow [RUN.md](RUN.md) to install the dependencies, fetch the bundled Python and run the app from source.

## Tests

Run all three gates before you open a pull request:

```sh
python3 -m unittest discover -s tests -v
npm test
npm run test:ui
```

New behaviour comes with a test. Write the test first and watch it fail.

## Never share real saves

A save file can hold account data. Never attach a save to an issue or pull request, and never commit one.

- Tests use made-up data only: `tests/fake_engine.py` for Python and `tests/ui/fake-bridge.js` for the editor page.
- The end-to-end test (`tests/e2e/real-save.spec.mjs`) reads a save of your own from `SAVE_LAB_REAL_SAVE` and stays on your computer.
- Don't paste SHA-256 hashes, account IDs or screenshots of a real save.

## Risk labels

An edit is labelled **Tested** only if it was seen working in game, or the notes of the vendored Save Garage version, v1.54.0 (the Status column of [What you can change](https://github.com/NotHGM/save-garage/blob/v1.54.0/README.md#what-you-can-change) in its README, and the notes in its engine modules), say it was tested on a PS5 or confirmed in game. Meditation and fencing keep their label from the v1.36.2 notes because v1.54.0 writes the same bytes for them; see [Tested completion parts](vendor/save-garage/UPSTREAM.md#tested-completion-parts). A control that changes several things carries the label of its riskiest part. Everything else is **Experimental**. If you promote an edit to Tested, say in the pull request how it was confirmed.

## Commits

Use small [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/), for example `fix(money): …`, `feat(ui): …` or `docs: …`.

## Translations

The interface strings live in `ui/i18n/en.json` and `ui/i18n/es.json`. After editing them, run `python3 scripts/bundle_ui_i18n.py` to rebuild `ui/i18n/strings.js`. The command-line messages live in `savelab/i18n.py`.

## Licence and Save Garage terms

GTA VI Save Lab is licensed under the GNU GPL v3 with Save Garage's additional terms. By contributing, you agree that your contribution is released under the same licence.

- Keep `vendor/save-garage` unchanged, including its [NOTICE](vendor/save-garage/NOTICE), [credits](vendor/save-garage/CREDITS.md) and [provenance](vendor/save-garage/UPSTREAM.md). The editor checks the SHA-256 of each engine module against `engine-sha256.json`.
- Keep the line "Based on Save Garage by NotHGM (https://github.com/NotHGM/save-garage)" in the README and in the app's legal notices.
- Keep it clear that this is a modified version of Save Garage, not the official one, and not endorsed by NotHGM. Use GTA VI Save Lab's own name and logo, not Save Garage's.
- Keep the credits to CoreyLyu76 and EizoVoid.
