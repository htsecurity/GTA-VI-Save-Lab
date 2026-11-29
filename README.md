# GTA VI Save Lab

[Español](README.es.md) · **English**

Local editor for **decrypted** GTA VI story-mode saves. Inspect Jason and Lucía’s attributes, adjust each character’s criminal profile, and unlock individual cheats or all 61 supported cheats. The editor writes changes to a new file and verifies the values it wrote.

Runs on **Windows, Linux, and macOS** with Python 3.10 or later. The same source package and examples work on all three platforms. Licensed under GPL-3.0.

To organize, verify, and export PS5 backups, see [HTransferPS5](https://github.com/htsecurity/HTransferPS5). If you find it helpful, you can star it on GitHub.

## Setup

1. Download the editor from [Releases](https://github.com/htsecurity/GTA-VI-Save-Lab/releases) or choose **Code → Download ZIP**.
2. Download and extract the **source code** for [Save Garage v1.36.2](https://github.com/NotHGM/save-garage/releases/tag/v1.36.2). Use the directory containing `engine/`. The editor checks the SHA-256 hashes of the modules it runs.
3. Keep a backup of your save and get a decrypted copy of the manual slot you want to edit. The [GarlicTransfer documentation](https://github.com/earthonion/GarlicTransfer) covers downloading and decrypting PS5 saves. The internal story file is usually named `SARC0004` or similar and starts with `JSAV`. The `sdimg_…` container is used to transfer the save to the console.
4. Open a terminal in the editor directory. On **Windows**, use `py -3` in place of `python3` in the examples. On **macOS and Linux**, use `python3`.

Replace `"./save-garage-1.36.2"` in the examples with the actual engine path. Keep the quotation marks if the path or filename contains spaces.

## Command-line language

Use `--lang en` for English help and editor messages. Spanish is the default and you can select it explicitly with `--lang es`. The option works before or after `inspect` or `edit`.

```sh
python3 save_lab.py --lang en --help
python3 save_lab.py edit --lang en --help
```

Command options and JSON keys are the same in both languages. Cheat names, requirements, and error details from the engine, Python, or the operating system retain their original wording.

## Inspect a save

```sh
python3 save_lab.py --lang en --engine "./save-garage-1.36.2" inspect "./SARC0004" --list-cheats
```

The JSON report shows current health, capacities, levels, criminal profile scores, the file hash, and cheat information. `--list-cheats` adds names, IDs, and requirements. Keep the report alongside your backups if it contains a hash of your save.

## Unlock cheats

Run this command to unlock all supported cheats in a save with the story completed.

```sh
python3 save_lab.py --lang en --engine "./save-garage-1.36.2" edit "./SARC0004" --output "./SARC0004-cheats" --unlock-cheats
```

To unlock individual cheats, repeat `--cheat` with the name or ID shown in the report.

```sh
python3 save_lab.py --lang en --engine "./save-garage-1.36.2" edit "./SARC0004" --output "./SARC0004-selected" --cheat "Body Armor" --cheat "Infinite Ammo"
```

For each selected cheat, the editor completes its tracker and sets its flag in the save’s unlock lists. Those edits are sufficient after the story is complete. To try cheats before the ending, `--allow-before-ending` also sets the flag that enables post-story features. Other menus may become visible early. [Unlock lists and tracker implementation in Save Garage](https://github.com/NotHGM/save-garage/commit/bf085451fc18fe4a1ddf85bbf7cb302ebdc52baf)

The engine recognizes 61 cheats. Its current catalog lacks an unlock ID for **Super Jump**. After loading the slot, check **Progress → Cheats**. Using a cheat can disable saves and trophies for that session. [Save Garage release notes](https://github.com/NotHGM/save-garage/releases/tag/v1.36.0)

## Attributes and criminal profiles

```sh
python3 save_lab.py --lang en --engine "./save-garage-1.36.2" edit "./SARC0004" --output "./SARC0004-attributes" --max-attributes --full-armour --health 250 --jason-profile 0 --lucia-profile 0
```

| Option | Effect |
| --- | --- |
| `--max-attributes` | Sets all four capacities to 100, strength to level 5, cardio and focus to level 4, the special meter to full, and editable skills to 99 for both characters. |
| `--health 250` | Sets the current health of the active character when the slot loads. |
| `--full-armour` | Refills armour and equips an available vest from each character’s inventory. |
| `--jason-profile` / `--lucia-profile` | Sets an individual criminal profile score. The engine accepts values from `-100` to `0.25`. |

### Professional, Hardened, Violent, and other ratings

`0` is the clean score and a starting point for checking the **Professional** rating. More negative scores raise the criminal profile. The engine has yet to confirm the exact thresholds for **Professional**, **Hardened**, **Violent**, **Psychopath**, and **Irredeemable**. The labels may vary with the game language. [Save Garage documentation](https://github.com/NotHGM/save-garage) · [NinjaSaves editor reference](https://ninjasaves.com/cheats/grand-theft-auto-vi-ppsa38500)

To reproduce a rating such as **Violent**, find another save of yours with that rating for the character in **Jason and Lucía**. Decrypt that slot, run `inspect`, and record `players.jason.profile` or `players.lucia.profile`. Apply the score to the same character in a test copy and check the rating in-game. You can use the same steps to compare ratings across saves.

### Reusable configuration

Copy the [attributes example](examples/max-attributes.json) or [single-cheat example](examples/one-cheat.json). Remove any keys for changes you wish to skip. Command-line options override matching JSON settings.

```sh
python3 save_lab.py --lang en --engine "./save-garage-1.36.2" edit "./SARC0004" --output "./SARC0004-new" --config "./examples/max-attributes.json"
```

## Load the edited copy on PS5

Keep your transfer files and the original container. In your transfer tool’s editor, open a copy of the same slot, replace only the internal JSAV file, and re-encrypt it for the destination account. Follow the upload guide in [HTransferPS5](https://github.com/htsecurity/HTransferPS5) or [the original GarlicTransfer project](https://github.com/earthonion/GarlicTransfer). In the game, choose **Load Game** and select the edited slot manually to verify the attributes and cheat menu.

If the editor rejects the input, check that it is a supported story-mode JSAV file. Choose a new name for the output in a local folder on a file system that supports hard links, such as APFS, NTFS, or ext4. If verification fails, keep the original and try a freshly decrypted copy.

## Development

```sh
python3 -m unittest discover -s tests -v
```

The public tests use synthetic data. This repository distributes code, documentation, and JSON examples. The editor uses [Save Garage](https://github.com/NotHGM/save-garage), which credits EizoVoid for the list of 61 cheats. See [LICENSE](LICENSE).
