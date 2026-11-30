# GTA VI Save Lab

[Español](README.es.md) · **English**

A free desktop editor for **decrypted** GTA VI story-mode saves. Open the save, then raise money up to what the game lets you spend, complete parts of the 100% checklist, unlock cheats, adjust Jason and Lucía, and browse every stat. Save Lab works on your computer and never changes the file you opened: each edit goes into a new file, and the values written are read back and checked. Nothing to install: the app brings its own Python and the Save Garage 1.36.2 editing engine. Licensed under GPL-3.0.

![GTA VI Save Lab with a save open on the Overview tab](docs/screenshots/overview.png)

To organize, verify, and export PS5 backups, see [HTransferPS5](https://github.com/htsecurity/HTransferPS5). If you find it helpful, you can star it on GitHub.

## Download

Get the file for your computer from the [latest release](https://github.com/htsecurity/GTA-VI-Save-Lab/releases/latest).

| Computer | File | Status |
| --- | --- | --- |
| macOS, Apple Silicon | `…-mac-arm64.dmg` | Supported |
| macOS, Intel | `…-mac-x64.dmg` | Beta |
| Windows, 64-bit | `…-win-x64-setup.exe` (installer) or `…-win-x64-portable.exe` (runs without installing) | Beta |
| Linux, 64-bit | `….AppImage` | Beta |
| Command line, any system with Python 3.10+ | `GTA-VI-Save-Lab-cli-portable.zip` | See [Command line](#command-line) |

**Supported** means checked by hand on a Mac with Apple Silicon. **Beta** builds are built automatically in CI for each system, where the unpacked Windows and Linux apps also pass an automatic start-up test; the downloadable installers and the AppImage are not started there, and nobody has tried any beta build by hand yet. Please [report problems](https://github.com/htsecurity/GTA-VI-Save-Lab/issues).

The builds are not signed with a paid certificate (the macOS app is ad-hoc signed and not notarized; the Windows files are unsigned), so your system warns you the first time you open them.

### First open

**macOS**

1. Open the `.dmg` and drag **GTA VI Save Lab** to **Applications**.
2. Open it from Applications. macOS blocks the first open because the app isn't notarized. Close the message.
3. Go to **System Settings → Privacy & Security**, scroll to the message about GTA VI Save Lab, click **Open Anyway** and confirm. From then on it opens normally.

On macOS 15 and later, right-click → **Open** no longer gets past this check; use **Open Anyway**.

**Windows**

Run the installer (`-setup.exe`) or the portable `.exe`. If SmartScreen shows "Windows protected your PC", click **More info → Run anyway**.

**Linux**

```sh
chmod +x GTA-VI-Save-Lab-*.AppImage
./GTA-VI-Save-Lab-*.AppImage
```

The AppImage needs FUSE 2 (`libfuse.so.2`), which Ubuntu 22.04 and later don't install by default. If it doesn't open and says "AppImages require FUSE to run", install it once with `sudo apt install libfuse2t64` on Ubuntu 24.04 and later, or `sudo apt install libfuse2` on Ubuntu 22.04. Install `libfuse2`, not the `fuse` package, which conflicts with fuse3. To run it without installing anything, unpack it with `./GTA-VI-Save-Lab-*.AppImage --appimage-extract` and start `./squashfs-root/AppRun`.

Where unprivileged user namespaces are restricted (Ubuntu 24.04 and later restrict them through AppArmor), the AppImage starts with Chromium's sandbox turned off. These are known limitations of the beta; please [report problems in Issues](https://github.com/htsecurity/GTA-VI-Save-Lab/issues).

## Using the app

1. Click **Open save** (or drop the file on the Open screen) and pick the **decrypted JSAV story file**. Encrypted `sdimg_…` containers, undecoded ASAV files and other files are refused with "This isn't a decrypted GTA VI story save", and nothing is offered for editing.
2. Plan your edits on the tabs below. Nothing is written yet.
3. Click **Save edited copy** and choose a **new** file name. Save Lab refuses a name that already exists, the file you opened, or a folder it can't write to, and writes nothing in those cases.

The interface is in English or Spanish. It follows your system language (English for any other language), and the language menu at the top right remembers your choice.

If the engine can't read one part of a save, which is common early in the story, only that section shows "Not available for this save"; everything else still works.

### Tested and Experimental

Every edit carries a label:

- **Tested**: seen working in game, or confirmed in the Save Garage 1.36.2 notes: the Status column of [What you can change](https://github.com/NotHGM/save-garage/blob/v1.36.2/README.md#what-you-can-change) in its README and the notes below it. They say money (without the extra stacks), named stats (except distances and the story and styles percentages) and the four capacity bars were tested on a PS5, and that gym memberships, map discoveries, meditation and fencing were confirmed in game.
- **Experimental**: not confirmed in game yet. Keep your backup at hand.

A control that changes several things carries the label of its riskiest part. For example, **Max out attributes for both** is Experimental because it also raises levels and skills, although the capacity bars it fills are tested on their own.

### The tabs

| Tab | What it does | Label |
| --- | --- | --- |
| **Overview** | Cheats unlocked, completion, balances found, health, file size, SHA-256 and engine version. Read only. | — |
| **Money** | The bank account, Family Savings and each character's cash. Type a value or press **To max** / **All to max**; max is what the game lets you spend. A balance of 0 isn't stored in the save, so it isn't listed: get a little money in game, save, and open the save again. | Tested |
| | **Allow extra stacks above the spendable limit**: lets the bank go past the spendable max with Save Garage's extra money stacks. Off by default. | Experimental |
| **Cheats** | Unlock all 61 cheats the engine knows, or tick the ones you want. **Use cheats before finishing the story** sets the flag the game normally sets after the ending. Using a cheat in game turns off saving and trophies for that session. Super Jump has no unlock ID yet. | Experimental until confirmed in game |
| **Characters** | Capacity bars, levels, lowest skill and criminal profile for Jason and Lucía. Edits: **Max out attributes for both** (fills the four capacity bars and raises levels, skills and the special meter), criminal profile (−100 to 0.25; Clean is 0), health of the active character, and **Fill armour** (refills armour and puts on a vest each character already owns). | Experimental. The four capacity bars on their own are tested, but the switch also raises levels and skills. |
| **Completion** | The 100% figure now and after your picks, worked out on a copy in memory. Tick parts to complete; **Select tested parts** ticks only the tested ones. | Tested: Gyms, Discovery, Activities (meditation) and Fencing. Experimental: Compendium, Challenges, Robberies, Other activities, Hoops, Vehicles and Collectibles. |
| **Stats** | Search and browse every stat in the save. Editing values needs the **Advanced: edit raw stats** switch. The Save Garage notes confirm named stats on a PS5 except distances and the story and styles percentages. | Experimental (raw stat edits) |
| **About** | Credits, licence and the notices below. | — |

| Money | Completion |
| --- | --- |
| ![Money tab with four balances and their spendable maximum](docs/screenshots/money.png) | ![Completion tab with the tested parts selected](docs/screenshots/completion.png) |
| **Cheats** | **Characters** |
| ![Cheats tab with three of 61 cheats unlocked](docs/screenshots/cheats.png) | ![Characters tab with capacity bars and levels for Lucía and Jason](docs/screenshots/characters.png) |

The screenshots use made-up data. The app also follows your system's dark theme ([screenshot](docs/screenshots/overview-dark.png)), and the interface is available in Spanish ([screenshot](docs/screenshots/es-money.png)).

## Get a decrypted save

Save Lab opens a decrypted story file. It does not connect to a PS5 or to any save service.

Keep a backup of your save and get a decrypted copy of the manual slot you want to edit. The [GarlicTransfer documentation](https://github.com/earthonion/GarlicTransfer) covers downloading and decrypting PS5 saves, and [HTransferPS5](https://github.com/htsecurity/HTransferPS5) helps you organize, verify, and export them. The internal story file is usually named `SARC0004` or similar and starts with `JSAV`. The `sdimg_…` container is used to transfer the save to the console.

## Load the edited copy on PS5

Keep your transfer files and the original container. In your transfer tool's editor, open a copy of the same slot, replace only the internal JSAV file, and re-encrypt it for the destination account. Follow the upload guide in [HTransferPS5](https://github.com/htsecurity/HTransferPS5) or [the original GarlicTransfer project](https://github.com/earthonion/GarlicTransfer). In the game, choose **Load Game** and select the edited slot manually to check your changes.

If Save Lab refuses to save, choose a new name in a local folder on a file system that supports hard links, such as APFS, NTFS, or ext4. If verification fails, keep the original and try a freshly decrypted copy.

## Command line

The portable command-line editor (`GTA-VI-Save-Lab-cli-portable.zip` in each release) runs on Windows, Linux, and macOS with Python 3.10 or later. It includes the Save Garage 1.36.2 engine, so there is nothing else to download. It covers cheats, attributes, criminal profiles, health and armour; money, completion and stats are in the desktop app.

Open a terminal in the extracted folder. On **Windows**, use `py -3` in place of `python3`.

```sh
python3 save_lab.py --help
python3 save_lab.py edit --help
```

Help and messages are in English by default. Add `--lang es` for Spanish; it works before or after `inspect` or `edit`. Command options and JSON keys are the same in both languages. Cheat names, requirements, and error details from the engine, Python, or the operating system keep their original wording.

### Inspect a save

```sh
python3 save_lab.py inspect "./SARC0004" --list-cheats
```

The JSON report has these sections: `sha256` and `bytes` (the file hash and size), `players` (each character's criminal profile score and skills), `capacities`, `levels`, `world` (the time of day, current health and armour), `cheats`, `money` (the balances and their maximums), `completion` (the 100% figure, the checklist lines and which parts can be completed) and `stats` (how many stats can be edited). A section the engine can't read in that save shows `"available": false`, and the rest of the report still works. `--list-cheats` adds names, IDs, and requirements. Keep the report alongside your backups if it contains a hash of your save.

### Unlock cheats

```sh
python3 save_lab.py edit "./SARC0004" --output "./SARC0004-cheats" --unlock-cheats
python3 save_lab.py edit "./SARC0004" --output "./SARC0004-selected" --cheat "Body Armor" --cheat "Infinite Ammo"
```

For each selected cheat, the editor completes its tracker and sets its flag in the save's unlock lists. Save Garage's notes say that is enough after the story ending; we haven't confirmed it in game yet. To try cheats before the ending, `--allow-before-ending` also sets the flag that enables post-story features. Other menus may become visible early. [Unlock lists and tracker implementation in Save Garage](https://github.com/NotHGM/save-garage/commit/bf085451fc18fe4a1ddf85bbf7cb302ebdc52baf)

The engine recognizes 61 cheats. Its current catalog lacks an unlock ID for **Super Jump**. After loading the slot, check **Progress → Cheats**. Using a cheat in game turns off saving and trophies for that session. [Save Garage release notes](https://github.com/NotHGM/save-garage/releases/tag/v1.36.0)

### Attributes and criminal profiles

```sh
python3 save_lab.py edit "./SARC0004" --output "./SARC0004-attributes" --max-attributes --full-armour --health 250 --jason-profile 0 --lucia-profile 0
```

| Option | Effect |
| --- | --- |
| `--max-attributes` | Sets all four capacities to 100, strength to level 5, cardio and focus to level 4, the special meter to full, and editable skills to 99 for both characters. The app and the JSON report count levels from 0, so these show as 4/4 and 3/3. |
| `--health 250` | Sets the current health of the active character when the slot loads. |
| `--full-armour` | Refills armour and equips an available vest from each character's inventory. |
| `--jason-profile` / `--lucia-profile` | Sets an individual criminal profile score. The engine accepts values from `-100` to `0.25`. |

`0` is the clean score and a starting point for checking the **Professional** rating. More negative scores raise the criminal profile. The engine has yet to confirm the exact thresholds for **Professional**, **Hardened**, **Violent**, **Psycho**, and **Irredeemable**, and the labels may vary with the game language. To reproduce a rating such as **Violent**, run `inspect` on another save of yours with that rating, record `players.jason.profile` or `players.lucia.profile`, apply the score to the same character in a test copy, and check the rating in game. [Save Garage documentation](https://github.com/NotHGM/save-garage) · [NinjaSaves editor reference](https://ninjasaves.com/cheats/grand-theft-auto-vi-ppsa38500)

### Reusable configuration

Copy the [attributes example](examples/max-attributes.json) or [single-cheat example](examples/one-cheat.json) and remove the keys for changes you wish to skip. The attributes example also has `"unlock_cheats": true`, which unlocks all 61 cheats (Experimental); remove that line if you only want the attributes, armour, health and criminal profiles. Command-line options override matching JSON settings.

```sh
python3 save_lab.py edit "./SARC0004" --output "./SARC0004-new" --config "./examples/max-attributes.json"
```

Keep the quotation marks if a path contains spaces. The output must be a new file name: the editor never overwrites a file.

## Development

See [RUN.md](RUN.md) to run the app from source and [CONTRIBUTING.md](CONTRIBUTING.md) for the tests and rules. Changes are listed in [CHANGELOG.md](CHANGELOG.md). The public tests use made-up data only.

## Credits

Based on Save Garage by NotHGM (https://github.com/NotHGM/save-garage)

GTA VI Save Lab is a modified version of Save Garage, not the official one, and it is not made, checked, supported, or endorsed by NotHGM. The editing engine is Save Garage v1.36.2, vendored unchanged with its [NOTICE](vendor/save-garage/NOTICE), [credits](vendor/save-garage/CREDITS.md), and [provenance](vendor/save-garage/UPSTREAM.md). Save Garage builds on gta6-save-editor by CoreyLyu76 (the money editor), and its list of 61 cheats comes from GTA-VI-61-CheatCodes-Unlocker by EizoVoid.

Licensed under the GNU GPL v3 with Save Garage's additional terms; see [LICENSE](LICENSE) and [NOTICE](vendor/save-garage/NOTICE).

## Disclaimers

- GTA VI Save Lab is not affiliated with Sony Interactive Entertainment, Rockstar Games, GarlicTransfer or Save Garage.
- Story mode only. Never use edited saves online.
- Back up your saves before editing. Save Lab never overwrites a file, but an edited save can still misbehave in game, especially after Experimental edits.
- Free software under the GPL-3.0, with no warranty.
