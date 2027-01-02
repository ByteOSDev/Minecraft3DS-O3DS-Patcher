# Separate-title CIA builder

`tools/build_cia.py` is the packaging stage for the isolated **Minecraft: Old 3DS Edition** title. It uses the project's makerom RSF template and creates either the separate base title or its matching update title.

## Required local inputs

The builder requires components extracted from your own USA CIA and the patched output from the USA patch engine:

- original source CIA (used to validate source identity and preserve title/ticket versions)
- patched `code.bin`
- patched `exheader.bin`
- original `romfs.bin`
- patched `icon.bin` (SMDH)
- local `makerom` and `ctrtool` executables

It does not download game content, modify the source CIA, or overwrite an existing output.

## Output identities

| Package | Title ID | Product code |
|---|---|---|
| Base | `000400000F4D434F` | `KTR-P-MC3O` |
| Update | `0004000E0F4D434F` | `KTR-U-MC3O` |

The update is a patch title targeting the separate base title. The retail USA title IDs are rejected as output IDs.

## Commands

Base:

```bash
python3 tools/build_cia.py --kind base \
  --source-cia /path/to/USA-base.cia \
  --code /path/to/patched-base/code.bin \
  --exheader /path/to/patched-base/exheader.bin \
  --romfs /path/to/base/romfs.bin \
  --icon /path/to/patched-base/icon.bin \
  --makerom ./tools/makerom --ctrtool ./tools/ctrtool \
  --output build/old-3ds-edition/Minecraft-Old-3DS-Edition.cia
```

Update:

```bash
python3 tools/build_cia.py --kind update \
  --source-cia /path/to/USA-update.cia \
  --code /path/to/patched-update/code.bin \
  --exheader /path/to/patched-update/exheader.bin \
  --romfs /path/to/update/romfs.bin \
  --icon /path/to/patched-update/icon.bin \
  --makerom ./tools/makerom --ctrtool ./tools/ctrtool \
  --output build/old-3ds-edition/Minecraft-Old-3DS-Edition-Update.cia
```

## Validation performed

Before publishing the output, the builder:

1. checks the source CIA's TMD and ticket title IDs;
2. verifies the source title is the expected USA base or update;
3. retargets the three ExHeader identity fields in a copy;
4. builds a new CIA using the project's makerom RSF template;
5. checks that the generated TMD and ticket use the expected separate title ID;
6. preserves the source title and ticket versions;
7. extracts the rebuilt CIA with ctrtool and compares code, icon, and RomFS hashes;
8. checks the rebuilt ExHeader application, title, and unique IDs;
9. refuses to overwrite an existing output.

## Important status

This packaging tool is implemented, but it is **not yet an end-to-end release builder**. The USA base and exact USA 1.9.19 update patch profiles pass fixture-level structural and IPS round-trip validation. The builder itself has not yet been validated against complete real USA CIA components, the desktop GUI does not yet orchestrate component extraction and packaging, and no generated CIA has been tested on an Original 3DS. Do not treat a locally built CIA as hardware-verified.


## Desktop GUI workflow

The GUI's **BUILD CIA PAIR** action calls `tools/build_from_gui.py`. Select:

- your original USA base CIA;
- your original USA 1.9.19 update CIA;
- the locally built `mc3ds-patcher` executable from the companion `3DSMinecraft-USA/build/` folder;
- the already generated conflict-checked NuMC3DS package folder (it must contain `luma/titles/000400000F4D434F/code.ips`);
- the project's `tools/` folder must contain `ctrtool` and `makerom`.

The workflow exports patched components for both source CIAs, extracts and fingerprint-checks the original USA update executable, applies the merged package IPS to that exact executable, and invokes this builder for the separate base and update titles. Both CIA outputs are staged and verified before being published to `build/old-3ds-edition/`. Existing output files cause the workflow to stop rather than overwrite them.

This is structural verification only. The resulting pair still requires installation and testing on an Original 3DS before it can be described as working.
