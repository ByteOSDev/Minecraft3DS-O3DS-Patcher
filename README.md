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

## First development tool: inspect your own CIA

Python 3.10+:

```bash
python3 tools/inspect_cia.py "/path/to/your/Minecraft.cia"
```

To extract the executable temporarily and calculate its hash, use your local `ctrtool` utility:

```bash
python3 tools/inspect_cia.py "/path/to/your/Minecraft.cia" --extract --tools-dir ./tools
```

For an encrypted CIA that needs a seed database, add `--seeddb "/path/to/seeddb.bin"`. The tool writes no game content and does not modify the CIA. Share the JSON report (not the CIA) when asking for profile support.

## Current contents
- `evidence/from-3DSML/`: exact copies of the four diagnostic files formerly in `ByteOSDev/3DSML/temp/`.
- `tools/ips_audit.py`: read-only IPS parser and overlap reporter.
- `tools/inspect_cia.py`: CIA identity validation and optional local executable fingerprinting.
- `tests/test_inspect_cia.py`: helper tests.
- `docs/STATUS.md`: compatibility findings and development requirements.

## Safety and integrity
The patcher will only write output when an exact supported executable profile is matched. Non-overlapping IPS records do not prove compatibility. Use only game files dumped from your own console; do not distribute game CIAs, decrypted executables, or copyrighted game assets. Keep clean backups and test on a recoverable setup.
