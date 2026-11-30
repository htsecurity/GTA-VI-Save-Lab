# HTransferPS5 and GTA VI Save Lab: plug-and-play transfer app and save editor

Date: 2026-11-30 · Status: draft for approval · Repos: `htsecurity/HTransferPS5`, `htsecurity/GTA-VI-Save-Lab`

## Intent and why

The owner wants two open-source desktop apps that people actually use, star and recommend. Income is not a goal.
Success is users, GitHub stars and reputation, which come from apps that look good and work with no fuss on Windows,
macOS and Linux, plus clear English presentation on GitHub and Reddit.

1. **HTransferPS5** becomes the owner's own, polished version of GarlicTransfer: download it, open it, and within a
   couple of clicks pull saves from a PS5, keep them in a local library, edit GTA VI saves, and send saves back. No
   separate GarlicTransfer, Python or other installs.
2. **GTA VI Save Lab** becomes a desktop save editor with a real interface (it is a command-line tool today), for
   people who already have a decrypted GTA VI story save. HTransferPS5 ships with the same editor already installed.

## Goals

- One download per platform; first launch works without installing anything else.
- HTransferPS5 performs PS5 Data Transfer itself (discovery, pairing, download, upload) using GarlicTransfer's code.
- A guided first run: language, GarlicSaves sign-in, find the PS5, pair if needed. After that, the main screen is
  "Download from PS5" and "Send to PS5".
- GTA VI editor v1 with a graphical interface: money, cheats (all 61), criminal profile (Professional, Violent and the
  other ratings), attributes, health and armour, 100% completion parts, and a stats browser.
- One shared editor: the editor lives in Save Lab and HTransferPS5 bundles a pinned release of it.
- English everywhere by default (repos, UI, releases, posts), Spanish kept as a second language.
- A launch kit: release notes, screenshots/GIFs in English, Reddit post drafts for launch and each update.

## Non-goals (v1)

- Editing vehicle records ("force-saved modded cars"). Save Garage marks that section read-only because it is
  protected by a checksum. It becomes a separate research spike; it ships only if the checksum is understood.
- Rewriting the PS5 transfer protocol in JavaScript.
- Jailbroken-console features from GarlicTransfer (local worker/oracle payloads), its skins, and its own editor.
- Online/multiplayer anything. Story mode only.
- Accounts, telemetry, analytics, ads or paid tiers.
- Posting to Reddit on the owner's behalf. The owner posts; we prepare the material.

## Anti-goals (would make this a failure even if it technically works)

- A user hits a dependency error, a terminal, or a "download this other thing first" step.
- A save is lost: every edit and every receive creates a new version; nothing overwrites the only copy.
- Breaking upstream licences or credit terms (see Credits and licensing), or looking like an official Sony,
  Rockstar, GarlicTransfer or Save Garage product.
- Hard-coding a shared GarlicSaves key (GarlicSaves revoked shared keys; each installation authorises itself).

## Constraints

- **Licences.** Both apps are GPL-3.0. GarlicTransfer (earthonion) is GPL-3.0. Save Garage (NotHGM) is GPL-3.0 with
  section-7 additional terms in its `NOTICE`: keep the NOTICE file; show the exact line
  `Based on Save Garage by NotHGM (https://github.com/NotHGM/save-garage)` in the README and in the app's legal
  notices; state clearly in README and app that this is a modified version, not the official one, and not endorsed;
  use a different name and logo. Save Garage in turn credits CoreyLyu76 (gta6-save-editor) and EizoVoid (cheat list).
- **GarlicSaves.** Key derivation for transfer sessions and save decrypt/encrypt run on the volunteer GarlicSaves
  service. Each installation must be authorised once with the user's own GarlicSaves account (device-code flow, as in
  GarlicTransfer `electron/device_auth.cjs` and Save Garage 1.30+). This is the one unavoidable first-run step.
- **Upstream velocity.** GarlicTransfer ships almost daily (v0.4.15 on 2026-11-30); PS5 firmware updates can break the
  protocol. Our copy must be easy to resync with upstream protocol fixes.
- **Platform realities** (learned on 2026-11-26 on macOS 27):
  - macOS: an app needs `NSLocalNetworkUsageDescription` and a consistent signature (ad-hoc at minimum) or its
    Python child processes get `Errno 65 No route to host`. Unsigned/un-notarised downloads trigger Gatekeeper.
  - Windows: unsigned installers trigger SmartScreen; receiving uploads needs inbound firewall rules for TCP 1004/1005
    and UDP 1006 (GarlicTransfer ships `Garlic-Firewall-Helper.bat`).
  - Linux: binding ports below 1024 for upload needs privilege (GarlicTransfer uses `pkexec`).
  - Ports 1004–1006 are shared with any other Data Transfer tool; only one may run a transfer at a time.
- **GTA VI save facts** (from Save Garage and our 2026-11-26 tests): the story file is a JSAV inside an encrypted
  `sdimg_` container; some slots come back from GarlicSaves undecoded (ASAV) and must be skipped, not fatal; the load
  menu label comes from the slot's own `param.sfo`; cheats need Save Garage 1.36's unlock-list edits, not just
  completed trackers; the Cheats menu appears only after the story ending (an "allow before ending" switch exists).

## Approaches considered

Transfer engine:

- **A. Bring GarlicTransfer's transfer code into HTransferPS5 and bundle a Python runtime (chosen).** Reuses code
  proven against real consoles; no installs. Costs about 60–80 MB more per app and a resync routine for upstream.
- B. Rewrite the protocol in JavaScript. Lighter app, but weeks of work and high risk of breaking against the PS5.
- C. Ship GarlicTransfer inside and drive it. Fast, but not "our version", two interfaces, breaks on upstream updates.

Editor delivery:

- **1. Desktop editor app in Save Lab with the same editor UI that HTransferPS5 embeds (chosen).** One editor to
  maintain, same look in both apps.
- 2. A separate Python GUI. Different look and twice the maintenance.

Product shape (decided by the owner): two separate apps; HTransferPS5 comes with the editor installed.

## Architecture

### Shared pieces

- **Bundled Python runtime.** A relocatable CPython 3.12 build per target (python-build-standalone: macOS arm64 and
  x86_64, Windows x64, Linux x64) with `cryptography` installed at build time, shipped in the app's resources. Both the
  transfer engine and the editor run on it. Nothing is looked up on the user's PATH.
- **Editor package (Save Lab).** Python core (today's `save_lab.py` logic) exposed as a local JSON-RPC-over-stdio
  service, plus a web UI (`ui/`: HTML/CSS/JS, no framework required) that talks to it through the host app. The Save
  Garage engine modules it needs are vendored at a pinned version with the hash lock that exists today
  (`engine-sha256.json`), together with Save Garage's `NOTICE` and credits. Save Lab publishes each release as a
  versioned archive.
- **Design system.** One set of design tokens (colours, type, spacing, components) used by both apps, light and dark.
  Style, palette and fonts chosen with the `ui-ux-pro-max` skill. No Sony, PlayStation or Rockstar logos.

### HTransferPS5

- Electron app (existing repo: `app/`, `lib/`, `mcp/`).
- `lib/transfer/`: GarlicTransfer's transfer logic ported from its `electron/*.cjs` (discovery, pairing store,
  download layout, GarlicSaves device auth and remote oracle relay, paths) and its `poc/dt_*.py` + templates, each
  file with an attribution header. `UPSTREAM.md` records the GarlicTransfer version/commit; `scripts/sync-upstream`
  diffs our copy against a chosen upstream tag so protocol fixes can be pulled in deliberately.
- Library (existing): imports every receive as a new version with SHA-256 manifests; exports for sending.
- Editor: vendors the pinned Save Lab release (hash-checked at build time). Flow: pick a GTA VI version in the library →
  decrypt via GarlicSaves (same installation key) → edit → re-encrypt for the save's own account → store as a new
  library version → "Send to PS5". Undecodable slots are listed as "can't edit", not errors.
- MCP server: kept, read-only, as today.
- First-run wizard and two-button home as in Goals. Platform helpers: macOS ad-hoc signing plus the local-network
  usage string at build time; Windows firewall rule offered (elevated) the first time the user sends a save; Linux
  privilege prompt for upload ports as GarlicTransfer does.
- Updates: a non-blocking "new version available" notice from GitHub Releases; no self-installing updater in v1.
- Base: port from the latest GarlicTransfer tag at implementation time (v0.4.15 or newer), not the older local clone.
- GarlicSaves identity: the device-auth request names the client "HTransferPS5 installation" (GarlicTransfer sends
  "GarlicTransfer installation"), so the operator can tell the clients apart. *(builder's call)*
- macOS first open: since macOS 15, Control-click → Open no longer bypasses Gatekeeper; the README and the first-run
  help show System Settings → Privacy & Security → Open Anyway. If builds stay ad-hoc signed, the update notice also
  tells the user to re-allow Local Network if macOS asks again, and the app recognises `Errno 65` and links to the
  fix. (Whether macOS re-asks after an ad-hoc-signed update is suspected, not confirmed.) *(builder's call)*
- Existing features stay: "Find public saves", the generic file inspector and the read-only MCP server.
  *(builder's call; the owner's rule is never to remove working features)*

### GTA VI Save Lab

- Python core + CLI (kept for power users, same commands as today) + the shared editor UI.
- Desktop shell: a small Electron app that bundles the same Python runtime and opens a decrypted JSAV file
  (drag-and-drop or file picker), shows the editor, and saves an edited copy next to it. It does not talk to
  GarlicSaves or the PS5 in v1; the README points to HTransferPS5 for the full download-edit-send flow.

### Editor features v1

| Area | Behaviour |
| --- | --- |
| Money | Bank, Family Savings, cash per character up to what the game lets you spend; Save Garage's over-limit stacks only behind an "experimental" toggle, off by default |
| Cheats | List of all 61 with name, effect and how the game unlocks them; unlock all or pick; "allow before ending" behind an advanced toggle with its warning |
| Criminal profile | Per character, numeric score plus presets (clean baseline for Professional, and saved-from-your-own-save values for others), with the honest note that exact thresholds are unconfirmed |
| Character | Attributes to max, health, armour/vest |
| 100% completion | Save Garage's completion parts; tested ones on by default, experimental ones opt-in |
| Stats | Searchable list with the game's names; editing behind an "advanced" switch |
| Safety | Every edit writes a new file/version; values are read back and verified; each control shows Tested or Experimental |

## Credits and licensing

- README and About screen of each app: GPL-3.0; "HTransferPS5 includes code from GarlicTransfer by earthonion";
  `Based on Save Garage by NotHGM (https://github.com/NotHGM/save-garage)`; "modified version, not official, not
  endorsed by NotHGM"; credits to CoreyLyu76, EizoVoid and the GarlicSaves volunteers; Save Garage `NOTICE` kept in
  the bundle and the repo.
- Disclaimers: not affiliated with Sony Interactive Entertainment, Rockstar Games, GarlicTransfer or Save Garage;
  story mode only; back up saves first.

## English-first repos and launch

- READMEs default to English (`README.md`), Spanish in `README.es.md`. UI language follows the system, English
  fallback, Spanish selectable. English issue templates, CONTRIBUTING, SECURITY, changelog.
- v1.0.0 release for each repo with installers, changelog, screenshots and a short GIF of the main flow captured with
  Playwright on sample data. GitHub topics and social preview images.
- Reddit kit: English post drafts for the launch and for each update, with images; a list of subreddits chosen after
  checking each one's rules on self-promotion and save modding; posting is done by the owner.

## Verification

"Tested" on an editor control means one of: the owner saw it work in game on their PS5, or Save Garage's own notes
say it was confirmed on a PS5. Everything else shows "Experimental". *(builder's call)*

Before the Reddit launch the owner contacts the GarlicSaves operator to say a separately named client will send
transfer and decrypt/encrypt jobs, and asks whether they're fine with the expected load. Development does not wait
for the answer; the launch date does. *(builder's call)*

- Unit tests (Node `node --test`, Python `unittest`), Playwright UI tests, and per-OS CI packaging smoke tests (bundled
  Python imports `cryptography`, transfer and editor modules import, app starts).
- Editor round trips on synthetic test data in CI and on the owner's real saves locally (never committed).
- Each release: the owner runs one real download and one real upload against a PS5 before announcing it.

## Risks

- Upstream protocol changes or PS5 firmware updates break transfers until resynced.
- GarlicSaves availability or policy changes (it is a volunteer service).
- Unsigned builds show Gatekeeper and SmartScreen warnings, which hurts "plug and play" (see open questions).
- Save Garage engine changes; we stay pinned and update deliberately.
- Trademark-adjacent names ("PS5", "GTA VI") are common for fan tools but carry some risk.

## Left to the builder

Module layout, IPC between Electron and the Python services, UI component details within the design system, CI
matrix and packaging mechanics, how the editor archive is vendored, and test structure.

## Owner decisions (2026-11-30)

1. **Git history: rewrite both repos so they start in English.** One clean English history per repo, force-pushed;
   stars stay; tags and releases v0.x are recreated. This happens first, before any v1 work lands.
2. **No paid code signing.** Builds stay ad-hoc signed on macOS and unsigned on Windows. The README, the release notes
   and the first-run help explain the one-time "Open Anyway" (macOS 15+) and "Run anyway" (SmartScreen) steps.
3. **Real-PS5 testing is on the owner's Apple Silicon Mac only.** macOS (Apple Silicon) is the supported platform at
   v1.0. Windows, Linux and Intel macOS builds ship labelled **beta** in the README, the release notes and the Reddit
   posts until someone confirms a real download and upload on them; the posts invite testers.
4. **Cheats.** The owner got cheats working in game through a method ChatGPT applied, details unknown. The editor's
   "unlock all cheats" counts as Tested only after the owner confirms it in game on their PS5 with the v1 editor (part
   of the v1.0 release check); until then it shows Experimental.
