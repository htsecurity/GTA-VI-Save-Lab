# GTA VI Save Lab

[Español](README.es.md) · **English**

![GTA VI Save Lab: a free editor for GTA VI story saves, shown with a made-up demo save](docs/images/banner-en.png)

**Free GTA 6 (GTA VI) save editor for PS5 story saves, in English and Spanish.**

[![Save Lab 1.1 in a 1-minute video with a made-up demo save: open a save, set money, add saved outfits, complete checklist parts and save an edited copy. Click to download the MP4 (no sound).](docs/images/promo-en.gif)](https://github.com/htsecurity/GTA-VI-Save-Lab/releases/download/v1.1.0/GTA-VI-Save-Lab-1.1-promo-en.mp4)

[![Latest release](https://img.shields.io/github/v/release/htsecurity/GTA-VI-Save-Lab?label=release)](https://github.com/htsecurity/GTA-VI-Save-Lab/releases/latest)
[![Downloads](https://img.shields.io/github/downloads/htsecurity/GTA-VI-Save-Lab/total?label=downloads)](https://github.com/htsecurity/GTA-VI-Save-Lab/releases)
[![Licence: GPL-3.0](https://img.shields.io/badge/licence-GPL--3.0-blue)](LICENSE)

**[Download for Windows, macOS and Linux](https://github.com/htsecurity/GTA-VI-Save-Lab/releases/latest)** · [Command line](#command-line)

- **Money:** the bank up to your BuckMe tier's limit (Standard $15,000 · Silver $100,000 · Gold $500,000 · Black $2,000,000), and savings and cash up to the game's limit.
- **Saved outfits** for Lucía and Jason, new in 1.1: ready-made outfits that Save Garage tested on a PS5, added into free saved-outfit slots. It is not a garment editor.
- **The 100% checklist:** complete gyms, discoveries and other parts. Plus Jason's and Lucía's attributes, health and armour, and every stat.
- **The file you open never changes.** Each edit goes into a new copy, and every value written is read back and checked.
- **No network code.** Save Lab has no code that connects anywhere; its links only open in your browser.

Save Lab edits **decrypted** story saves on your computer. It brings its own Python and the Save Garage 1.54.0 editing engine, so there is nothing else to install. Every edit is labelled **Tested** or **Experimental**.

> [!NOTE]
> **Where things stand.** Save Lab 1.1 was tested end to end on copies of real saves on a Mac (open, edit, save the copy, read it back). A copy saved by Save Lab 1.1 has not been loaded on a PS5 yet. Earlier edited saves made with Save Garage's engine, in an older version, did load and work on our PS5 (money and 100% checklist parts). Cheats did not show up in that test. Keep a backup of your save.

⭐ If Save Lab helped you, a star helps other players find it.

**Need help?** If something isn't clear, ask in the video comments or [open an issue](https://github.com/htsecurity/GTA-VI-Save-Lab/issues) (never attach your save file): I'll try to help everyone.

Official downloads only from [Releases](https://github.com/htsecurity/GTA-VI-Save-Lab/releases). Need a garage, a 3D wardrobe or a built-in PS5 transfer? [Save Garage](https://github.com/NotHGM/save-garage) does those.

## Video tutorials

[![Watch the full tutorial on YouTube: MAX money in GTA VI on PS5 without jailbreak](https://img.youtube.com/vi/D-oJakhgjRg/maxresdefault.jpg)](https://www.youtube.com/watch?v=D-oJakhgjRg)

- ▶ **Full tutorial (3.5 min):** [MAX money in GTA VI on PS5 without jailbreak + cheats unlocked (experimental)](https://www.youtube.com/watch?v=D-oJakhgjRg)
- ▶ **Short: back up your PS5 saves:** [youtube.com/shorts/Uc3q78FvIQc](https://youtube.com/shorts/Uc3q78FvIQc)
- ▶ **Short: edit a GTA VI save:** [youtube.com/shorts/xAtZPHhgaKU](https://youtube.com/shorts/xAtZPHhgaKU)
- ▶ **Short: load the edited save on your PS5:** [youtube.com/shorts/EF4yBFnHOYs](https://youtube.com/shorts/EF4yBFnHOYs)
- ▶ **1-minute overview:** [GTA VI Save Lab: free editor for GTA VI story saves](https://www.youtube.com/watch?v=5ML4EJAwyK4)

En español: [tutorial completo](https://www.youtube.com/watch?v=0BGYkJ6Bp5w). The narration is an AI voice generated locally; questions are welcome in the video comments. All videos: [htsecurity on YouTube](https://www.youtube.com/@htsecuritygithub).

## How it works

![How it works: download the save with GarlicTransfer, edit it with Save Lab, put it back with GarlicTransfer](docs/images/how-it-works-en.png)

1. **Download** your save from the PS5 to your computer with [GarlicTransfer](https://github.com/earthonion/GarlicTransfer). See [Get a decrypted save](#get-a-decrypted-save).
2. **Edit** it on your computer with Save Lab, which writes a new, edited copy. See [Edit your save](#edit-your-save).
3. **Put it back** on the PS5 with GarlicTransfer, then load the slot in the game. See [Load the edited save on your PS5](#load-the-edited-save-on-your-ps5--step-by-step).

GarlicTransfer moves the save; Save Lab only edits the file. Save Lab does not connect to a PS5 or to any save service.

## Download

Get the file for your computer from the [latest release](https://github.com/htsecurity/GTA-VI-Save-Lab/releases/latest).

| Computer | File | Status |
| --- | --- | --- |
| macOS, Apple Silicon | `…-mac-arm64.dmg` | ✅ Supported |
| macOS, Intel | `…-mac-x64.dmg` | Beta |
| Windows, 64-bit | `…-win-x64-setup.exe` (installer) or `…-win-x64-portable.exe` (runs without installing) | Beta |
| Linux, 64-bit | `….AppImage` | Beta |
| Command line, any system with Python 3.10+ | `GTA-VI-Save-Lab-cli-portable.zip` | See [Command line](#command-line) |

- **Supported** means checked by hand on a Mac with Apple Silicon.
- **Windows (beta):** verified in CI on Windows: installs, starts and loads the editing engine. Not yet tried by hand.
- **Linux and Intel macOS (beta):** built automatically in CI. CI also starts the unpacked Linux app and loads the engine; the AppImage and the Intel Mac build are not started there. Nobody has tried them by hand yet.

Please [report problems](https://github.com/htsecurity/GTA-VI-Save-Lab/issues).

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

<details>
<summary>The AppImage doesn't open ("AppImages require FUSE to run")</summary>

The AppImage needs FUSE 2 (`libfuse.so.2`), which Ubuntu 22.04 and later don't install by default. Install it once:

- Ubuntu 24.04 and later: `sudo apt install libfuse2t64`
- Ubuntu 22.04: `sudo apt install libfuse2`

Install `libfuse2`, not the `fuse` package, which conflicts with fuse3. To run it without installing anything, unpack it with `./GTA-VI-Save-Lab-*.AppImage --appimage-extract` and start `./squashfs-root/AppRun`.

Where unprivileged user namespaces are restricted (Ubuntu 24.04 and later restrict them through AppArmor), the AppImage starts with Chromium's sandbox turned off.

These are known limitations of the beta; please [report problems in Issues](https://github.com/htsecurity/GTA-VI-Save-Lab/issues).

</details>

## Get a decrypted save

Save Lab opens a decrypted story file. It does not connect to a PS5 or to any save service. To get that file, use [GarlicTransfer](https://github.com/earthonion/GarlicTransfer) by earthonion. Its README sums it up: "Upload and Download PS5 saves to a latest firmware console. Without a jailbreak." It moves saves through the PS5's own Data Transfer. It needs a GarlicSaves account, and its Decrypt and Encrypt upload the save to GarlicSaves volunteer workers.

New to GarlicTransfer? Open the first-time guide below before the three steps: it covers installing, signing in, pairing and downloading.

<details>
<summary><b>First time with GarlicTransfer: install, sign in, pair, download</b></summary>

**Install Python first (macOS and Linux).** GarlicTransfer runs on your own Python 3.10 or later with the packages in its `requirements.txt` (`cryptography` and `psutil`), and its macOS app doesn't include them. Install Python 3.10 or later and those packages first (see [GarlicTransfer's README](https://github.com/earthonion/GarlicTransfer)). GarlicTransfer's build settings bundle Python with its Windows build; we haven't tried that.

**Install GarlicTransfer.** On a Mac, install it with [HTransferPS5](https://github.com/htsecurity/HTransferPS5) 0.3.1 or later (our companion app, described below): **Transfer → Install GarlicTransfer** (version 0.4.5). GarlicTransfer needs macOS's local network access to find the PS5; the official macOS download doesn't ask for it, and HTransferPS5's installer adds that request to its copy. When macOS asks whether GarlicTransfer may find devices on local networks, choose **Allow**. On Windows and Linux, get GarlicTransfer from [its releases](https://github.com/earthonion/GarlicTransfer/releases).

**Create a GarlicSaves account** at [garlicsaves.com/register](https://garlicsaves.com/register), the address GarlicTransfer's README gives.

**Sign in with GarlicSaves** (before pairing). Open **Settings**, keep **Use remote oracle (no jailbroken console needed)** ticked, and click **Authorize this installation**. Your browser opens GarlicSaves: check that the code matches and approve it with your GarlicSaves account.

**Pair with the PS5.**

1. **Locate PS5** → **Find PlayStations**, and choose your PS5 as **OFW**.
2. Click **Pair this PS5**.
3. On the PS5: **Settings → System → System Software → Data Transfer**, then select **GarlicTransfer Pairing**. "Can't transfer data" is expected; wait until GarlicTransfer says "Paired!".

GarlicTransfer 0.4.5 forgets the pairing when it restarts, so pair again after reopening it. Version 0.4.11 and later remember it.

**Download your saves.**

1. **PS5 to PC** → **Browse Console Saves**. The PS5 stays at its home screen.
2. If GarlicTransfer asks, press the PS5's power button until it beeps, then release it.
3. Tick **all** of GTA VI's saves, not just the slot you'll edit, and click **Download selected**.
4. When you're done: **Finish and reboot console** → **Continue**.

The files land in `Documents/GarlicTransfer/`, in a folder for your console.

**Back up the download with HTransferPS5.** **Create backup** → **Choose folder and save**, pick your console's folder (the one with `Saves` and `Transfer-Metadata`), then **Verify** ("Integrity verified").

Edit a manual slot, not the autosave.

</details>

1. **Download** all of GTA VI's saves with GarlicTransfer (**PS5 to PC**), not just the slot you'll edit. Copy this download somewhere safe, or import it into HTransferPS5, before you change anything.
2. **Decrypt:** **Local files** → the container of the **manual slot** you want to edit (`sdimg_SAVEDATASARC000N`) → **Decrypt & edit**.
3. **Export the story file:** select it → **More ▾** → **Export file**. It is usually named `SARC0004` or similar and starts with `JSAV`. Open that file in Save Lab. Exporting from GarlicTransfer into Save Lab hasn't been recorded end to end yet; if Save Lab refuses the file, see [If something goes wrong](#if-something-goes-wrong).

The `sdimg_…` container is used to transfer the save to the console; Save Lab edits the story file inside it.

[HTransferPS5](https://github.com/htsecurity/HTransferPS5) ([releases](https://github.com/htsecurity/HTransferPS5/releases)) is our companion app (these features need 0.3.1 or later). It keeps a local library of your PS5 saves: import a GarlicTransfer download, verify it with SHA-256, and export copies. It also installs GarlicTransfer 0.4.5 on macOS, and has step-by-step receive and send guides, a small GTA VI story editor (needs Python 3.10+) and Find saves. It is tested by hand on macOS; the Windows and Linux builds are built in CI. If you find it helpful, you can star it on GitHub.

## Edit your save

1. **Open.** Click **Open save** (or drop the file on the Open screen) and pick the **decrypted JSAV story file**. Encrypted `sdimg_…` containers, undecoded ASAV files and other files are refused with "This isn't a decrypted GTA VI story save", and nothing is offered for editing. No file yet? See [Get a decrypted save](#get-a-decrypted-save) above.
2. **Pick your edits** on the tabs. Nothing is written yet.
3. **Save edited copy.** Choose a **new** file name (the suggestion is `<your file>-edited`). Save Lab refuses a name that already exists, the file you opened, or a folder it can't write to, and writes nothing in those cases. When it's done it says "Your original save is unchanged."

> [!NOTE]
> **Tested** means seen working in game, or confirmed in the Save Garage v1.54.0 notes.
> **Experimental** means not confirmed in game yet. Keep your backup at hand.

| Money | Completion |
| --- | --- |
| ![Money tab with four balances: the bank's max is its BuckMe tier's limit, and savings and cash go up to the game's limit](docs/screenshots/money.png) | ![Completion tab with the tested parts selected](docs/screenshots/completion.png) |
| **Cheats** | **Characters** |
| ![Cheats tab with three of 62 cheats unlocked](docs/screenshots/cheats.png) | ![Characters tab with capacity bars and levels for Lucía and Jason](docs/screenshots/characters.png) |
| **Outfits** | **Outfits, in Spanish** |
| ![Outfits tab: Lucía's tested outfits, one ticked to go into an empty slot, and her saved-outfit slots; Jason has no free slot](docs/screenshots/outfits.png) | ![The Outfits tab in Spanish (Conjuntos), with the same made-up outfits](docs/screenshots/es-outfits.png) |

The screenshots use made-up data. A save opens on the Overview tab ([screenshot](docs/screenshots/overview.png)). The app also follows your system's dark theme ([screenshot](docs/screenshots/overview-dark.png)), and the interface is available in Spanish ([Money](docs/screenshots/es-money.png), [Outfits](docs/screenshots/es-outfits.png)). It follows your system language (English for any other language), and the language menu at the top right remembers your choice.

If the engine can't read one part of a save, which is common early in the story, only that section shows "Not available for this save"; everything else still works.

<details>
<summary><b>What each tab does, and its label</b></summary>

| Tab | What it does | Label |
| --- | --- | --- |
| **Overview** | Cheats unlocked, completion, balances found, health, file size, SHA-256 and engine version. Read only. | — |
| **Money** | The bank account, Family Savings and each character's cash. Type a value or press **To max** / **All to max**. Max is your BuckMe tier's limit for the bank (Standard $15,000 · Silver $100,000 · Gold $500,000 · Black $2,000,000; the game raises the tier as the story goes on), and the game's limit for savings and cash. A bank already above its tier's limit is shown as it is, with a note. A balance of 0 isn't stored in the save, so it isn't listed: get a little money in game, save, and open the save again. | Tested. Editing a bank that is above its tier's limit is Experimental. |
| | **Allow extra stacks past your BuckMe tier's limit**: lets the bank go past your tier's limit with Save Garage's extra money stacks. Off by default. | Experimental |
| **Cheats** | Unlock the 62 cheats the engine knows, or tick the ones you want. Each one is marked unlocked in the save's unlock list and its tracker completed (Save Garage's edit; EizoVoid reports testing 61 of them on a PS5, and Super Jump's unlock ID, found later, is not tested on a PS5 yet). The game lists cheats after the story ending; **Use cheats before finishing the story** sets the flag that allows them earlier and may show other post-story menus. Using a cheat in game turns off saving and trophies for that session. | Experimental: not yet confirmed in game |
| **Characters** | Capacity bars, levels, lowest skill and criminal profile for Jason and Lucía. Edits: **Max out attributes for both** (fills the four capacity bars and raises levels, skills and the special meter; Jason's strength stops at the game's top level for him), criminal profile (−100 to 4; the clean score is 0), health of the active character, and **Fill armour** (refills armour and gives the vest each character already owns its full armour; if the vest isn't on, wear it from a wardrobe in the game). If a character's strength or body value is out of step, for example after Save Lab 1.0's Max out attributes, the tab warns you, and Max out attributes in 1.1 repairs it. | Experimental. The four capacity bars on their own are tested, but the switch also raises levels and skills, and the repair is not tested on a PS5 yet. |
| **Outfits** | Saved outfits for Lucía and Jason. These are ready-made outfits that Save Garage tested on a PS5 (29 for Lucía, 8 for Jason), not a garment editor. Tick outfits to add them into free saved-outfit slots, up to the 10 the game lists, or remove a saved outfit. Adding an outfit also puts its garments in the character's wardrobe. An outfit whose add would also change the game's unlock lists on your save isn't offered, and the tab says why. Outfit names are the game's own English names. | Tested: adding an outfit into an empty slot. Experimental: removing an outfit, adding into a slot the game emptied, or replacing an outfit. |
| **Completion** | The 100% figure now and after your picks, worked out on a copy in memory. Tick parts to complete; **Select tested parts** ticks only the tested ones. It completes parts of the 100% checklist, not the whole 100%. Other activities also unlocks the arcade games, race series and drone venues in the game's menus. | Tested: Gyms, Discovery, Activities (meditation) and Fencing. Experimental: Compendium, Challenges, Robberies, Other activities, Hoops, Vehicles and Collectibles. |
| **Stats** | Search and browse every stat in the save. Editing values needs the **Advanced: edit raw stats** switch. The Save Garage notes confirm named stats on a PS5 except distances and the story and styles percentages. | Experimental (raw stat edits) |
| **About** | The app and engine versions, links (GitHub, Check for updates, Report a problem, Source code, Support Save Garage), credits, licence and the notices below. Links open in your browser. | — |

</details>

<details>
<summary><b>Where the Tested labels come from</b></summary>

- **Tested**: seen working in game, or confirmed in the Save Garage v1.54.0 notes: the Status column of [What you can change](https://github.com/NotHGM/save-garage/blob/v1.54.0/README.md#what-you-can-change) in its README, and the notes in its engine. They say money up to the bank's tier limit (without the extra stacks), named stats (except distances and the story and styles percentages), the four capacity bars and the saved outfits Save Lab offers were tested on a PS5, and that gym memberships and map discoveries were confirmed in game.
- **Meditation and fencing** were confirmed in game in the [Save Garage 1.36.2 notes](https://github.com/NotHGM/save-garage/blob/v1.36.2/README.md#what-you-can-change). They stay Tested because the 1.54.0 engine writes the same bytes for them as 1.36.2 did ([how this was checked](vendor/save-garage/UPSTREAM.md#tested-completion-parts)).
- **Experimental**: not confirmed in game yet. Keep your backup at hand.

A control that changes several things carries the label of its riskiest part. For example, **Max out attributes for both** is Experimental because it also raises levels and skills, although the capacity bars it fills are tested on their own.

</details>

## Load the edited save on your PS5 — step by step

![Put the edited save back on the PS5: steps in GarlicTransfer, on the PS5 and in the game](docs/images/load-on-ps5-en.png)

> [!WARNING]
> **Back up first.** Before you change anything, keep the untouched save you downloaded with GarlicTransfer (its original `sdimg_…` files) somewhere safe. [HTransferPS5](https://github.com/htsecurity/HTransferPS5) can keep it in a library and check it with SHA-256.
>
> These steps haven't been done with a Save Lab copy yet. They are GarlicTransfer's own steps, done with GarlicTransfer 0.4.2 and a story file from another save. Story mode only: never use edited saves online.

**You need:** GarlicTransfer signed in and paired with your PS5, the download of all of GTA VI's saves from this PS5, and your edited copy from Save Lab. See [Get a decrypted save](#get-a-decrypted-save) if you don't have these yet.

Your GarlicTransfer download must be newer than your last save on the PS5. If you've played and saved since you downloaded, download again and redo the decrypt, export and edit before step 1.

**In GarlicTransfer, on your computer**

1. Go to **Local files**. Pick your console and user, then the game, then the container of the **same manual slot** you edited (named like `sdimg_SAVEDATASARC000N`). Click **Decrypt & edit**. If the workspace from the export is still open, go straight to step 2.
2. Select the story file `SARC000N`, then **More ▾** → **Replace file…**, and pick your Save Lab copy (Save Lab names it `SARC000N-edited` by default). The file keeps its name `SARC000N`.
3. Leave **Use current ID** ticked. It is ticked by default and keeps the save on its own account.
4. Click **Save & encrypt**. To "Replace … with your edited save? A backup will be created first.", click **Continue**.
5. On the PS5, delete **all** of that game's saves: its saved data, not the game itself. GarlicTransfer's upload asks you to delete the original saves first. This removes **every** save of that game from the console, and the upload puts back only what is in your download. That is why you download all of GTA VI's saves, and why the download must be newer than your last save (see **You need**).
6. Back in GarlicTransfer: **PC to PS5** → **Prepare Upload**. Choose the destination user, tick the game, and click **Upload**.

**On the PS5**

7. Go to **Settings → System → System Software → Data Transfer** → **Continue**, then select **GarlicTransfer** and follow the prompts (GarlicTransfer's README mentions **Start transfer**). Don't press the PS5's power button during the upload. When it's done, press **Cancel** in GarlicTransfer.

**In the game**

8. Choose **Load Game** and pick the slot you edited. The slot keeps its old name but loads the edited progress. For cheats, check **Progress → Cheats**.

> [!NOTE]
> The button names are from GarlicTransfer 0.4.5 with its default layout. That is the version HTransferPS5 installs on macOS, and these buttons have the same names in 0.4.2 and in 0.4.15 (the latest on 30 November 2026). GarlicTransfer has no Spanish interface. Decrypt and Encrypt upload the save to GarlicSaves volunteer workers.

### If something goes wrong

- **The slot doesn't load, or something looks wrong:** stop playing on it and go back to your backup. Nobody has had to restore one yet, so there is no tested procedure. Your originals are safe in two places: the untouched download you kept (for example in HTransferPS5), and the container GarlicTransfer replaced, which it keeps in `Other Needed Data/Backups/`. The expected route is to put the original container back in GarlicTransfer, then delete that game's saves on the PS5 and upload it the same way (steps 5–7).
- **Save Lab refuses to save:** choose a new name in a local folder on a file system that supports hard links, such as APFS, NTFS, or ext4.
- **Verification fails:** keep the original and try a freshly decrypted copy.
- **"This isn't a decrypted GTA VI story save":** you opened the encrypted `sdimg_…` container or a file that isn't a decrypted JSAV. Export the story file from the decrypted save (see [Get a decrypted save](#get-a-decrypted-save)). A slot can also come back undecoded (ASAV), and Save Lab can't edit those.

## FAQ

<details>
<summary><b>Do I need a jailbreak?</b></summary>

No. GarlicTransfer's README says: "Upload and Download PS5 saves to a latest firmware console. Without a jailbreak." It uses the PS5's own Data Transfer, and GarlicSaves volunteer workers handle the keys, the decrypting and the encrypting, so you need a GarlicSaves account. These steps have been run on one PS5 so far.

</details>

<details>
<summary><b>Is it free?</b></summary>

Save Lab is free and open source under the GPL-3.0. GarlicTransfer and GarlicSaves are separate projects with their own terms; GarlicTransfer needs a GarlicSaves account.

</details>

<details>
<summary><b>Is it safe for my save?</b></summary>

Save Lab never changes the file you open: every edit goes into a new file, and the values written are read back and checked. An edited save can still misbehave in game, especially after Experimental edits, and nobody has loaded a Save Lab copy on a PS5 yet. Back up your saves before editing, and start with the Tested edits.

</details>

<details>
<summary><b>Does it work on Windows or Linux?</b></summary>

In beta. Windows is verified in CI on Windows: installs, starts and loads the editing engine. Not yet tried by hand. The Linux and Intel Mac builds are built in CI, and nobody has tried them by hand yet either. Only macOS on Apple Silicon is supported. The command-line editor runs anywhere with Python 3.10 or later. Please [report problems](https://github.com/htsecurity/GTA-VI-Save-Lab/issues).

</details>

<details>
<summary><b>Do the cheats work?</b></summary>

Cheats are Experimental: Save Lab marks them unlocked in the copy, but we haven't seen them in game yet, so keep your backup. The engine knows 62 cheats. The game lists cheats after the story ending, unless you use **Use cheats before finishing the story**. Using a cheat turns off saving and trophies for that session.

</details>

<details>
<summary><b>I used Max out attributes in Save Lab 1.0. What now?</b></summary>

Keep your backup. Save Lab 1.0 wrote Jason's strength one level above the game's top level for him. Open the save in Save Lab 1.1: if the Characters tab warns that a character's strength or body value is out of step, **Max out attributes for both** sets it back within the game's top level and repairs the body value. That repair is Experimental: it is not tested on a PS5 yet.

</details>

<details>
<summary><b>Will it give me 100%?</b></summary>

No. It completes parts of the 100% checklist, not the whole 100%. The Completion tab shows the figure before and after your picks.

</details>

<details>
<summary><b>Will it get me banned? Can I go online?</b></summary>

Save Lab is for story mode only. Never use edited saves online.

</details>

## Command line

The portable command-line editor (`GTA-VI-Save-Lab-cli-portable.zip` in each release) runs on Windows, Linux, and macOS with Python 3.10 or later. It includes the Save Garage 1.54.0 engine, so there is nothing else to download. It covers cheats, attributes, criminal profiles, health and armour; money, saved outfits, completion and stats are in the desktop app.

Open a terminal in the extracted folder. On **Windows**, use `py -3` in place of `python3`.

```sh
python3 save_lab.py --help
python3 save_lab.py edit --help
```

Help and messages are in English by default. Add `--lang es` for Spanish; it works before or after `inspect` or `edit`. Command options and JSON keys are the same in both languages. Cheat names, requirements, and error details from the engine, Python, or the operating system keep their original wording.

<details>
<summary><b>Inspect a save</b></summary>

```sh
python3 save_lab.py inspect "./SARC0004" --list-cheats
```

The JSON report has these sections: `sha256` and `bytes` (the file hash and size), `players` (each character's criminal profile score and skills), `capacities`, `levels`, `world` (the time of day, current health and armour), `cheats`, `money` (the balances and their maximums), `outfits` (each character's saved-outfit slots and the tested outfits), `completion` (the 100% figure, the checklist lines and which parts can be completed), `stats` (how many stats can be edited) and `limits` (the criminal profile and health ranges). A section the engine can't read in that save shows `"available": false`, and the rest of the report still works. `--list-cheats` adds names, IDs, and requirements. Keep the report alongside your backups if it contains a hash of your save.

</details>

<details>
<summary><b>Unlock cheats</b></summary>

```sh
python3 save_lab.py edit "./SARC0004" --output "./SARC0004-cheats" --unlock-cheats
python3 save_lab.py edit "./SARC0004" --output "./SARC0004-selected" --cheat "Body Armor" --cheat "Infinite Ammo"
```

For each selected cheat, the editor completes its tracker and sets its flag in the save's unlock lists. Save Garage's notes say that is enough after the story ending; we haven't confirmed it in game yet. To try cheats before the ending, `--allow-before-ending` also sets the flag that enables post-story features. Other menus may become visible early. [Unlock lists and tracker implementation in Save Garage](https://github.com/NotHGM/save-garage/commit/bf085451fc18fe4a1ddf85bbf7cb302ebdc52baf)

The engine knows 62 cheats. EizoVoid reports testing 61 of them on a PS5; the unlock ID of **Super Jump** was found later and is not tested on a PS5 yet. After loading the slot, check **Progress → Cheats**. Using a cheat in game turns off saving and trophies for that session. [Save Garage notes](https://github.com/NotHGM/save-garage/blob/v1.54.0/README.md#what-you-can-change)

</details>

<details>
<summary><b>Attributes and criminal profiles</b></summary>

```sh
python3 save_lab.py edit "./SARC0004" --output "./SARC0004-attributes" --max-attributes --full-armour --health 250 --jason-profile 0 --lucia-profile 0
```

| Option | Effect |
| --- | --- |
| `--max-attributes` | Sets all four capacities to 100, cardio and focus to level 4, the special meter to full, and editable skills to 99 for both characters. Strength goes to the game's top level: level 5 for Lucía, level 4 for Jason. The app and the JSON report count levels from 0, so these show as 4/4 for Lucía's strength and 3/3 for the rest. It also repairs a strength or body value that is out of step (Experimental). |
| `--health 250` | Sets the current health of the active character when the slot loads. |
| `--full-armour` | Refills armour and gives the vest each character already owns its full armour (it doesn't put the vest on). |
| `--jason-profile` / `--lucia-profile` | Sets an individual criminal profile score. The engine accepts values from `-100` to `4`. |

`0` is the clean score. Higher is better: Save Garage's v1.54.0 notes put **Professional** at `4` (a PS5 showed it for Jason). More negative scores raise the criminal profile. The same notes say a PS5 showed **Hardened** for scores from about `-27` to `-24.2`. The thresholds for **Violent**, **Psycho**, and **Irredeemable** aren't confirmed, and the labels may vary with the game language. To reproduce a rating such as **Violent**, run `inspect` on another save of yours with that rating, record `players.jason.profile` or `players.lucia.profile`, apply the score to the same character in a test copy, and check the rating in game. [Save Garage documentation](https://github.com/NotHGM/save-garage) · [NinjaSaves editor reference](https://ninjasaves.com/cheats/grand-theft-auto-vi-ppsa38500)

</details>

<details>
<summary><b>Reusable configuration</b></summary>

Copy the [attributes example](examples/max-attributes.json) or [single-cheat example](examples/one-cheat.json) and remove the keys for changes you wish to skip. The attributes example also has `"unlock_cheats": true`, which unlocks the 62 cheats the engine knows (Experimental); remove that line if you only want the attributes, armour, health and criminal profiles. Command-line options override matching JSON settings.

```sh
python3 save_lab.py edit "./SARC0004" --output "./SARC0004-new" --config "./examples/max-attributes.json"
```

Keep the quotation marks if a path contains spaces. The output must be a new file name: the editor never overwrites a file.

</details>

## Development

See [RUN.md](RUN.md) to run the app from source and [CONTRIBUTING.md](CONTRIBUTING.md) for the tests and rules. Changes are listed in [CHANGELOG.md](CHANGELOG.md). The public tests use made-up data only.

## Credits and licence

[Based on Save Garage by NotHGM (https://github.com/NotHGM/save-garage)](https://github.com/NotHGM/save-garage) · [Support Save Garage](https://savegarage.dev/support)

GTA VI Save Lab is a modified version of Save Garage, not the official one, and it is not made, checked, supported, or endorsed by NotHGM. The editing engine is Save Garage v1.54.0, vendored unchanged with its [NOTICE](vendor/save-garage/NOTICE), [credits](vendor/save-garage/CREDITS.md), and [provenance](vendor/save-garage/UPSTREAM.md). Save Garage builds on gta6-save-editor by CoreyLyu76 (the money editor), and 61 of its 62 cheats come from GTA-VI-61-CheatCodes-Unlocker by EizoVoid. See its [credits](vendor/save-garage/CREDITS.md) for everyone else whose work it includes.

Moving saves to and from the PS5 relies on [GarlicTransfer](https://github.com/earthonion/GarlicTransfer) by earthonion and on the GarlicSaves volunteers who run its workers.

Licensed under the GNU GPL v3 with Save Garage's additional terms; see [LICENSE](LICENSE) and [NOTICE](vendor/save-garage/NOTICE).

### Disclaimers

- GTA VI Save Lab is not affiliated with Sony Interactive Entertainment, Rockstar Games, GarlicTransfer, GarlicSaves or Save Garage.
- Story mode only. Never use edited saves online.
- Back up your saves before editing. Save Lab never overwrites a file, but an edited save can still misbehave in game, especially after Experimental edits.
- Free software under the GPL-3.0, with no warranty.

## Privacy

- Save Lab works on your computer. It has no network code and does not connect to a PS5 or to any save service. Its links open in your browser.
- GarlicTransfer is different: its Decrypt and Encrypt upload your save to GarlicSaves volunteer workers.
- The command-line `inspect` report contains a hash of your save; keep it with your backups.
- When you [report a problem](https://github.com/htsecurity/GTA-VI-Save-Lab/issues), never attach a save file, and remove paths, hashes or names you'd rather keep private.
- The screenshots, images and public tests use made-up data only.
