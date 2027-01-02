#!/usr/bin/env python3
"""Stage a conflict-checked NuMC3DS 1.10 LayeredFS package for the separate Old 3DS title."""

from __future__ import annotations

import argparse
import hashlib
import os
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from merge_ips import apply_ips, encode_ips, merge_ips, parse_ips

TARGET_TITLE_ID = "000400000F4D434F"
USA_1919_CODE_SHA256 = "7e58f876a531428b484a4a71bdca364413ce86c6bb63250ca375605e41f260f0"

# Explicit, package-only resolution for the known map-radius overlap:
# USA compatibility requests 0x18; the Old-3DS NuMC3DS patch requests 0x30.
MAP_UPDATE_RADIUS_OFFSET = 0x62C498
MAP_UPDATE_RADIUS_ORIGINAL = 0x50
MAP_UPDATE_RADIUS_USA = 0x18
MAP_UPDATE_RADIUS_NUMC3DS = 0x30


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def merge_package_writes(
    original: bytes,
    compatibility_writes: dict[int, int],
    community_writes: dict[int, int],
) -> dict[int, int]:
    """Merge package patches, allowing only the verified map-radius policy overlap."""
    merged = dict(compatibility_writes)
    for address, value in community_writes.items():
        previous = merged.get(address)
        if previous is None or previous == value:
            merged[address] = value
            continue
        if address != MAP_UPDATE_RADIUS_OFFSET:
            raise ValueError(
                f"Patch conflict at code+0x{address:X}: different bytes from NuMC3DS"
            )
        if address >= len(original) or original[address] != MAP_UPDATE_RADIUS_ORIGINAL:
            raise ValueError(
                "Known mapUpdateRadius overlap has an unexpected original byte; "
                "refusing the package-specific resolution"
            )
        if previous != MAP_UPDATE_RADIUS_USA or value != MAP_UPDATE_RADIUS_NUMC3DS:
            raise ValueError(
                "Known mapUpdateRadius overlap has unexpected patch values; "
                "expected USA 0x18 and NuMC3DS 0x30"
            )
        merged[address] = MAP_UPDATE_RADIUS_NUMC3DS
    return merged


def package(base_code: Path, compatibility_ips: Path, community_build: Path, output: Path) -> Path:
    if not base_code.is_file():
        raise FileNotFoundError(f"Original USA 1.9.19 update code.bin not found: {base_code}")
    if not compatibility_ips.is_file():
        raise FileNotFoundError(f"Compatibility IPS not found: {compatibility_ips}")
    community_ips = community_build / "code.ips"
    community_romfs = community_build / "romfs"
    native_module = community_romfs / "numc3ds" / "native.bin"
    if not community_ips.is_file() or not community_romfs.is_dir() or not native_module.is_file():
        raise ValueError(
            "NuMC3DS build folder must contain code.ips and romfs/numc3ds/native.bin"
        )
    original = base_code.read_bytes()
    original_hash = sha256(original)
    if original_hash != USA_1919_CODE_SHA256:
        raise ValueError(
            "Wrong base executable: expected the validated USA 1.9.19 update code.bin "
            f"({USA_1919_CODE_SHA256}), received {original_hash}"
        )
    if output.exists():
        raise FileExistsError(f"Refusing to overwrite output folder: {output}")

    compatibility_data = compatibility_ips.read_bytes()
    community_data = community_ips.read_bytes()
    compatibility_writes = merge_ips([("USA compatibility IPS", compatibility_data)])
    community_writes = merge_ips([("NuMC3DS community IPS", community_data)])
    writes = merge_package_writes(original, compatibility_writes, community_writes)
    patched = apply_ips(original, writes)
    merged_patch = encode_ips(writes)

    # Validate the exact serialized artifact before staging any package files.
    serialized_writes = merge_ips([("merged package IPS", merged_patch)])
    if serialized_writes != writes:
        raise ValueError("Merged IPS serialization changed the merged byte writes")
    if apply_ips(original, serialized_writes) != patched:
        raise ValueError("Merged IPS does not reproduce the validated patched executable")

    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="numc3ds-stage-", dir=output.parent) as temp_name:
        stage = Path(temp_name) / "package"
        title_dir = stage / "luma" / "titles" / TARGET_TITLE_ID
        title_dir.mkdir(parents=True)
        (title_dir / "code.ips").write_bytes(merged_patch)
        shutil.copytree(community_romfs, title_dir / "romfs")
        manifest = (
            "NuMC3DS 1.10 / Old 3DS LayeredFS package\n"
            f"Target application title ID: {TARGET_TITLE_ID}\n"
            f"Source USA 1.9.19 code.bin SHA-256: {original_hash}\n"
            f"Compatibility IPS SHA-256: {sha256(compatibility_data)}\n"
            f"NuMC3DS IPS SHA-256: {sha256(community_data)}\n"
            f"Merged IPS SHA-256: {sha256(merged_patch)}\n"
            f"Patched executable SHA-256: {sha256(patched)}\n"
            f"IPS byte writes: {len(writes)}\n"
            "Map-radius overlap: retained NuMC3DS Old-3DS value 0x30 after exact source-byte checks.\n"
            "\n"
            "Copy the luma/ folder to the SD card after installing the matching separate-title base and update CIAs.\n"
            "The package was checked for IPS write conflicts; hardware compatibility is not implied.\n"
        )
        (stage / "PACKAGE-INFO.txt").write_text(manifest, encoding="utf-8")
        os.replace(stage, output)
    return output


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-code", type=Path, required=True,
                        help="original USA 1.9.19 update code.bin")
    parser.add_argument("--compat-ips", type=Path, required=True,
                        help="code.ips generated by 3DSMinecraft-USA")
    parser.add_argument("--community-build", type=Path, required=True,
                        help="NuMC3DS build/out/00040000001B8700 directory")
    parser.add_argument("--output", type=Path, required=True,
                        help="new output directory for the SD-card package")
    args = parser.parse_args()
    try:
        result = package(args.base_code, args.compat_ips, args.community_build, args.output)
        print(f"NuMC3DS LayeredFS package created: {result}")
        print(f"Target title directory: luma/titles/{TARGET_TITLE_ID}/")
        print("IPS merge passed: only the explicitly validated map-radius overlap was resolved.")
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
