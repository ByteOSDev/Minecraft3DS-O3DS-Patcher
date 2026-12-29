# Minecraft3DS-O3DS-Patcher

A local patching and diagnostics toolkit for Minecraft: New Nintendo 3DS Edition on Original 3DS.

## Goals
- Support the North American base game.
- Develop support for the North American community 1.10 update.
- Detect unsupported executable revisions before producing patches.

## Status

**Early development — USA 1.10 patch generation is not implemented yet.**

The known-good test configuration used the original Old-3DS bootstrap `code.ips` with the community ROMFS. Replacing it with the community-modified IPS caused a loader crash. The experimental concatenated IPS also crashed. The experimental file is retained as diagnostic evidence only.

The upstream Old-3DS patcher documents European base/update support. USA update support requires its own executable analysis and revision-specific patch definitions.

## Contents
- `evidence/from-3DSML/`: exact copies of the four diagnostic files previously in `ByteOSDev/3DSML/temp/`.
- `tools/ips_audit.py`: read-only IPS parser and overlap reporter.
- `docs/STATUS.md`: findings and requirements for USA update support.

## Run the inspector

Python 3.10+; no dependencies:

```bash
python3 tools/ips_audit.py evidence/from-3DSML/code.ips evidence/from-3DSML/code_patch.ips evidence/from-3DSML/combined_code.ips
```

It does not merge or apply patches. Non-overlapping IPS records do not prove compatibility.

Use only game files dumped from your own console. Do not distribute game CIAs, decrypted executables, or copyrighted game assets. Keep clean backups and test on a recoverable setup.
