# NuMC3DS 1.10 community update integration

The community update source is pinned as a Git submodule in the companion USA compatibility repository:

- Upstream: https://github.com/wyndchyme/numc3ds
- Pinned release: `b2333`
- Pinned commit: `939c5217a5fa1426781c377418052b9075c1fcc0`
- Upstream Makefile target: USA Minecraft 1.9.19 update, title ID `00040000001B8700`
- Upstream outputs: `build/out/00040000001B8700/code.ips` and `romfs/`

The NuMC3DS source already contains an Old 3DS startup path. This integration does not copy the upstream source or game assets into this repository; it consumes a locally built output folder.

## Build NuMC3DS

Initialize the submodule in your `3DSMinecraft-USA` checkout:

```bash
git submodule update --init --recursive
cd community/numc3ds
python3 -m venv .venv
.venv/bin/python -m pip install pyelftools
```

Use the original, locally extracted USA 1.9.19 update `code.bin` as the build's verification input. **Do not omit `BASE_CODE`**: without it, the upstream IPS builder skips original-byte checks for static patches and cannot filter unchanged bytes against the stock executable.

On Linux:

```bash
make PYTHON=.venv/bin/python BUILD_NUMBER=2333 BASE_CODE="/path/to/original-USA-update/code.bin"
```

On macOS with Homebrew GNU Make and FFmpeg 5:

```bash
PATH="$(brew --prefix ffmpeg@5)/bin:$PATH" gmake -j2 \\
  PYTHON=".venv/bin/python -I" BUILD_NUMBER=2333 \\
  BASE_CODE="/path/to/original-USA-update/code.bin"
```

The build requires devkitPro/devkitARM with libctru and the host tools listed by the upstream project. The output folder is:

```
community/numc3ds/build/out/00040000001B8700/
```

## Stage for the separate Old 3DS title

First run the USA patcher on your own USA update CIA with `--export-components`. The exact USA 1.9.19 update executable fingerprint is required; an unrelated update is rejected.

Then merge the compatibility IPS with NuMC3DS's IPS and stage the community ROMFS under the separate title ID:

```bash
python3 tools/package_numc3ds.py \
  --base-code "/path/to/original-USA-update/code.bin" \
  --compat-ips "/path/to/USA-update-export/code.ips" \
  --community-build "/path/to/3DSMinecraft-USA/community/numc3ds/build/out/00040000001B8700" \
  --output "build/numc3ds-1.10-old3ds"
```

The output contains:

```
build/numc3ds-1.10-old3ds/
  PACKAGE-INFO.txt
  luma/titles/000400000F4D434F/
    code.ips
    romfs/
```

The merger refuses conflicting writes. If the USA compatibility patch and NuMC3DS write different bytes to the same executable address, packaging stops instead of guessing which patch should win.

Copy the generated `luma/` folder to the SD card only after the matching separate-title base and update CIAs have been built and installed. The LayeredFS directory uses the separate base application title ID, not the retail USA title ID.

## Limitations

- The NuMC3DS submodule is pinned to build source, not a prebuilt CIA.
- The package script does not download or redistribute game files.
- The separate-title USA update CIA still needs full packaging verification and Original 3DS hardware testing.
- A clean IPS merge proves only that byte writes do not conflict; it does not prove runtime compatibility.
- Back up existing saves before testing. Do not move a world back and forth between 1.9 and 1.10; keep a separate test world for the community update.
