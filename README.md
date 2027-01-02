# Minecraft3DS-O3DS-Patcher

A local patching and diagnostics toolkit for Minecraft: New Nintendo 3DS Edition on Original 3DS.

## Goals
- Support the North American base game and official update.
- Produce a separately installed **Minecraft: Old 3DS Edition** HOME Menu title.
- Keep the retail New Nintendo 3DS title and other patchers' Luma title folders untouched.
- Add community 1.10 compatibility only after the official path is validated.

## Current status

**Development build — no hardware-verified USA CIA yet.** The USA base profile and exact USA 1.9.19 update profile now pass their fixture and IPS round-trip checks. The NuMC3DS 1.10 source is pinned separately, and a conflict-checking LayeredFS packager is available. Separate-title CIA packaging and Original 3DS runtime testing remain outstanding. The experimental merged IPS previously crashed and is not used.

## Separate installation target

The intended output is a separate HOME Menu application:

- Name: **Minecraft: Old 3DS Edition**
- Dedicated title ID: `000400000F4D434F`
- CIA output: `build/old-3ds-edition/Minecraft-Old-3DS-Edition.cia`
- Luma title folder: `luma/titles/000400000F4D434F/`

The original USA title IDs are only used to identify the input CIAs. The new build must not install as or write patches into retail title ID `00040000001B8700`. This isolates it from other patchers that target the retail title.

`install_target.py` defines the dedicated identity and guarded ExHeader retargeting. `tools/build_cia.py` now packages locally patched components into a separate-title base or update CIA and checks the generated TMD, ticket, ExHeader, and extracted content hashes. See [`docs/CIA_BUILD.md`](docs/CIA_BUILD.md). The builder now has a GUI-driven orchestration path that exports patched base/update components, applies the conflict-checked NuMC3DS merged update IPS, builds both separate-title CIA files, and runs structural round-trip verification. It has not yet been validated on an Original 3DS.

The USA 1.9.19 update profile is pinned to an exact executable SHA-256 and uses the same structural/IPS checks as the fixture test. The USA 1.10 community integration is documented in [`docs/NUMC3DS_1_10.md`](docs/NUMC3DS_1_10.md); it uses the upstream NuMC3DS source as a pinned submodule in the companion `3DSMinecraft-USA` repository and rejects conflicting IPS writes.

## Installation and quick start

See [`INSTALL.md`](INSTALL.md) for setup instructions.

```bash
cd ~
git clone https://github.com/ByteOSDev/Minecraft3DS-O3DS-Patcher.git
cd ~/Minecraft3DS-O3DS-Patcher
python3 run.py
```

On Windows, use `py run.py` if `python3` is unavailable. The app requires Python 3.10+, Tkinter, Git, and `ctrtool` for executable extraction. At launch, it checks GitHub's `main` branch and performs a fast-forward-only pull when the checkout is clean and behind.

## Patcher interface

Choose your own dumped USA base CIA and official USA update CIA, then press **Start Preflight**. The app validates title IDs, extracts executable fingerprints with local `ctrtool`, optionally accepts a local seed database for encrypted inputs, and writes reports to `build/reports/`. **OPEN REPORTS** opens that folder.

**START PREFLIGHT** performs metadata and executable checks. **BUILD CIA PAIR** runs the separate-title workflow: it uses the selected local USA patcher executable to export base/update components, applies the merged NuMC3DS IPS from the selected package folder to the exact USA 1.9.19 update executable, then builds and verifies both separate-title CIA files. Select the USA patcher executable from the companion repository's `build/mc3ds-patcher` and the existing `old3ds-package-mapradius` package folder. Outputs go to `build/old-3ds-edition/`. Existing outputs are never overwritten.

If `ctrtool` is missing, the GUI reveals **FIX CTRTOOL**. It downloads the official Project_CTR v1.3.0 release, verifies its SHA-256 checksum, and installs it into this checkout's `tools/` folder.

## Manual inspector

```bash
python3 tools/inspect_cia.py "/path/to/your/Minecraft.cia"
python3 tools/inspect_cia.py "/path/to/your/Minecraft.cia" --extract --tools-dir ./tools
```

The inspector does not modify the CIA. Share JSON reports, not game files, when requesting profile support.

## Current contents
- `patcher_gui.py` / `run.py`: desktop interface and launcher.
- `updater.py`: safe startup GitHub check and fast-forward-only pull.
- `ctrtool_installer.py`: checksum-verified ctrtool installer.
- `install_target.py`: isolated Old 3DS Edition title identity and output layout.
- `tools/ips_audit.py`: read-only IPS parser.
- `tools/inspect_cia.py`: CIA identity validation and executable fingerprinting.
- `tests/`: unit tests.
- `docs/STATUS.md`: compatibility findings and development requirements.

## Safety and integrity

Only generate output when an exact supported executable profile is matched. A profile mismatch must stop before output. Keep clean backups and test on a recoverable setup. Use only game files dumped from your own console; do not distribute game CIAs, decrypted executables, or copyrighted game assets.
