# Minecraft3DS-O3DS-Patcher

A local patching and diagnostics toolkit for Minecraft: New Nintendo 3DS Edition on Original 3DS.

## Goals
- Support the North American base game.
- Support the North American official 1.9.19 update.
- Add compatibility for the community 1.10 update.
- Detect unsupported executable revisions before producing patches.

## Current status

**Development build — no working USA patch output yet.** The USA update path previously crashed with the experimental merged IPS. This project does not reuse that file as a patch.

The official 1.9.19 update is the final official game version. The community 1.10 update is built on top of that version; it is not a replacement for the official update. Install/update the game to 1.9.19 first, then apply the community 1.10 content. Starting with an older base-only install and adding only the community 1.10 files is not a supported way to obtain all 1.9.19 content.

## Installation and quick start

See [`INSTALL.md`](INSTALL.md) for complete setup instructions. Quick start (clones the project into your home directory):

```bash
cd ~
git clone https://github.com/ByteOSDev/Minecraft3DS-O3DS-Patcher.git
cd ~/Minecraft3DS-O3DS-Patcher
python3 run.py
```

On Windows, use `py run.py` if `python3` is not available. The app requires Python 3.10+, Tkinter, Git, and `ctrtool` for executable extraction. At launch, it checks the GitHub `main` branch and runs a fast-forward-only `git pull` when the checkout is clean and behind. If local edits or divergent history are detected, it skips the pull to protect your changes; network/update failures do not prevent the app from opening.

## Patcher interface

The project now includes a terminal-inspired Python desktop interface with native file pickers:

```bash
python3 run.py
```

Choose your own dumped USA base CIA and official USA update CIA, then press **Start Preflight**. This first UI milestone validates the CIA title IDs, uses local `ctrtool` to extract executable fingerprints, and writes reports to `build/reports/`.

**Important:** Start currently performs preflight only. It does not generate a patch or a CIA yet. The exact USA Old-3DS executable profiles and community 1.10 compatibility changes still need to be implemented and tested. The app explicitly warns that there is nothing to install until patch generation is implemented.

Requirements: Python 3.10+, Tkinter, and Git. If `ctrtool` is missing, the GUI reveals a **FIX CTRTOOL** button that downloads the official Project_CTR v1.3.0 release, verifies its SHA-256 checksum, and installs it into this checkout's `tools/` folder. Supported automatic downloads: Apple Silicon/Intel macOS, x86_64 Linux, and Windows x64/x86. For other platforms, install `ctrtool` manually. For encrypted CIAs requiring a seed database, use the inspector directly with `--seeddb` for now.

## Manual inspector

```bash
python3 tools/inspect_cia.py "/path/to/your/Minecraft.cia"
python3 tools/inspect_cia.py "/path/to/your/Minecraft.cia" --extract --tools-dir ./tools
```

The inspector does not modify the CIA. Share JSON reports, not game files, when requesting profile support.

## Current contents
- `patcher_gui.py` / `run.py`: terminal-inspired desktop interface and launcher.
- `updater.py`: safe startup GitHub check and fast-forward-only pull.
- `ctrtool_installer.py`: checksum-verified installer for official Project_CTR ctrtool binaries.
- `tools/ips_audit.py`: read-only IPS parser and overlap reporter.
- `tools/inspect_cia.py`: CIA identity validation and optional local executable fingerprinting.
- `tests/test_inspect_cia.py`: helper tests.
- `docs/STATUS.md`: compatibility findings and development requirements.
- `docs/INTERFACE.md`: interface behavior and requirements.
- `evidence/from-3DSML/`: exact copies of the four diagnostic files formerly in `ByteOSDev/3DSML/temp/`.

## Safety and integrity
The patcher will only write output when an exact supported executable profile is matched. Non-overlapping IPS records do not prove compatibility. Use only game files dumped from your own console; do not distribute game CIAs, decrypted executables, or copyrighted game assets. Keep clean backups and test on a recoverable setup.
