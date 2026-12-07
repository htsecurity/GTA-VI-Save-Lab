# Run GTA VI Save Lab from source

Everything runs locally. There are no servers, ports or logins: the desktop app talks to its editor service over stdio, and the command line runs on its own.

## Requirements

- Node.js 22 and npm
- Python 3.10 or later, only for the command line and the Python tests (the desktop app uses its own bundled Python)

## Install

```sh
npm ci
node scripts/fetch-python.mjs mac-arm64   # or mac-x64, win-x64, linux-x64
```

`fetch-python.mjs` downloads the pinned python-build-standalone CPython 3.12 into `build/python/<target>` and checks it against `python-runtime.lock.json` before extracting.

## Run the desktop app

```sh
npx electron .            # or: npm start
npx electron . --smoke    # start the editor service, call hello, check the engine loads (prints "smoke: engine ok"), call hello through the editor page, exit 0 (1 on failure)
```

## Run the command line

```sh
python3 save_lab.py --help
python3 save_lab.py inspect "/path/to/SARC0004"
```

Use `py -3` on Windows. The engine in `vendor/save-garage` is used by default.

## Tests

```sh
python3 -m unittest discover -s tests -v   # Python: editor core, CLI, service, engine vendoring
npm test                                   # desktop shell (node --test)
npx playwright install chromium            # once
npm run test:ui                            # editor page against the fake bridge (made-up data)
```

To try the editor page in a browser without the app, open `ui/index.html?bridge=fake`.

### End-to-end test with a save of your own

```sh
SAVE_LAB_REAL_SAVE=/path/to/story.jsav npm run test:e2e
```

It works on a temporary copy of the save and never runs in CI. Optional: `SAVE_LAB_APP=/path/to/packaged/executable` tests a packaged build, and `SAVE_LAB_E2E_SHOTS=/some/folder` saves a screenshot per tab. Never commit the save or the screenshots.

## Build installers

```sh
npm run dist:mac     # dmg and zip for arm64 and x64, in dist/
npm run dist:win     # setup and portable exe
npm run dist:linux   # AppImage
```

Each script fetches the bundled Python for its targets first. Builds are not paid-signed: macOS is ad-hoc signed (identity `-`), Windows is unsigned.

## README screenshots

```sh
node scripts/readme_screenshots.mjs   # writes docs/screenshots/*.png from the fake bridge
node scripts/readme_banner.mjs        # writes docs/images/banner-en.png and banner-es.png (1280x640) from the fake bridge
```
