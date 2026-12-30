#!/usr/bin/env python3
"""Build and verify a separate-title Old 3DS Minecraft CIA from local components.

This tool never downloads game data or modifies the source CIA. It requires
locally extracted, already-patched code, ExHeader, icon, and RomFS components.
The output title ID is isolated from the retail New 3DS title.
"""
from __future__ import annotations

import argparse
import hashlib
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from install_target import (  # noqa: E402
    SOURCE_BASE_TITLE_ID,
    SOURCE_UPDATE_TITLE_ID,
    TARGET_BASE_TITLE_ID,
    TARGET_UPDATE_TITLE_ID,
    TARGET_UNIQUE_ID,
    retarget_exheader,
)

PRODUCT_BASE = "KTR-P-MC3O"
PRODUCT_UPDATE = "KTR-U-MC3O"


def align64(value: int) -> int:
    return (value + 63) & ~63


def signature_size(blob: bytes) -> int:
    if len(blob) < 4:
        raise ValueError("Signed CIA metadata is truncated")
    kind = int.from_bytes(blob[:4], "big")
    sizes = {0x10003: 0x240, 0x10000: 0x240,
             0x10004: 0x140, 0x10001: 0x140,
             0x10005: 0x80, 0x10002: 0x80}
    if kind not in sizes:
        raise ValueError(f"Unsupported CIA signature type 0x{kind:08X}")
    return sizes[kind]


def read_identity(path: Path) -> dict[str, int]:
    size = path.stat().st_size
    if size < 0x2020:
        raise ValueError("Input is not a valid CIA")
    with path.open("rb") as stream:
        header = stream.read(0x20)
        if len(header) != 0x20 or struct.unpack_from("<I", header, 0)[0] != 0x2020:
            raise ValueError("Expected a standard CIA header")
        cert_size, ticket_size, tmd_size = struct.unpack_from("<III", header, 8)
        if not 0x180 <= ticket_size <= 4 * 1024 * 1024:
            raise ValueError("Unsupported CIA ticket size")
        if not 0x180 <= tmd_size <= 4 * 1024 * 1024:
            raise ValueError("Unsupported CIA TMD size")
        cert_offset = align64(0x2020)
        ticket_offset = align64(cert_offset + cert_size)
        tmd_offset = align64(ticket_offset + ticket_size)
        if tmd_offset + tmd_size > size or ticket_offset + ticket_size > size:
            raise ValueError("CIA metadata extends outside the file")
        stream.seek(tmd_offset)
        tmd = stream.read(tmd_size)
        stream.seek(ticket_offset)
        ticket = stream.read(ticket_size)
        content_offset = align64(tmd_offset + tmd_size)
        content_size = struct.unpack_from("<Q", header, 0x18)[0]
    ts, ks = signature_size(tmd), signature_size(ticket)
    title_id = int.from_bytes(tmd[ts + 0x4C:ts + 0x54], "big")
    ticket_id = int.from_bytes(ticket[ks + 0x9C:ks + 0xA4], "big")
    if ticket_id != title_id:
        raise ValueError("CIA ticket and TMD title IDs disagree")
    if content_offset > size or content_size > size - content_offset:
        raise ValueError("CIA content section extends outside the file")
    return {
        "title_id": title_id,
        "version": int.from_bytes(tmd[ts + 0x9C:ts + 0x9E], "big"),
        "ticket_version": int.from_bytes(ticket[ks + 0xA6:ks + 0xA8], "big"),
        "tmd_version_offset": tmd_offset + ts + 0x9C,
        "ticket_version_offset": ticket_offset + ks + 0xA6,
    }


def preserve_versions(path: Path, source: dict[str, int]) -> None:
    with path.open("r+b") as stream:
        for offset, value in (
            (source["tmd_version_offset"], source["version"]),
            (source["ticket_version_offset"], source["ticket_version"]),
        ):
            stream.seek(offset)
            stream.write(value.to_bytes(2, "big"))


def make_rsf(kind: str, product: str, remaster_version: int) -> str:
    header = (ROOT / "src" / "data" / "BootstrapData.h").read_text(encoding="utf-8")
    match = re.search(r'R"MC3DS\((.*?)\)MC3DS"', header, re.S)
    if not match:
        raise RuntimeError("Could not load the project's validated makerom RSF template")
    rsf = match.group(1)
    rsf = rsf.replace("@PRODUCT_CODE@", product)
    rsf = rsf.replace("@UNIQUE_ID@", f"0x{TARGET_UNIQUE_ID:06X}")
    rsf = rsf.replace("Title: Proteus", "Title: Minecraft Old 3DS Edition")
    if kind == "update":
        rsf = rsf.replace("  Category: Application", "  Category: Patch\n  TargetCategory: Application")
    rsf = re.sub(r"  RemasterVersion: \d+", f"  RemasterVersion: {remaster_version}", rsf)
    return rsf


def run_checked(command: list[str], stage: str) -> str:
    result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, check=False)
    if result.returncode:
        raise RuntimeError(f"{stage} failed (exit {result.returncode}):\n{result.stdout[-5000:]}")
    return result.stdout


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def build(args: argparse.Namespace) -> Path:
    files = [args.source_cia, args.code, args.exheader, args.romfs, args.icon]
    for path in files:
        if not path.is_file():
            raise ValueError(f"Required input does not exist: {path}")
    source = read_identity(args.source_cia)
    update = args.kind == "update"
    expected_source = SOURCE_UPDATE_TITLE_ID if update else SOURCE_BASE_TITLE_ID
    target = TARGET_UPDATE_TITLE_ID if update else TARGET_BASE_TITLE_ID
    if source["title_id"] != expected_source:
        raise ValueError(f"Wrong source CIA title ID: {source['title_id']:016X}")
    if args.output.exists():
        raise FileExistsError(f"Refusing to overwrite existing output: {args.output}")
    if args.output.resolve() in {p.resolve() for p in files}:
        raise ValueError("Output path must not replace an input file")

    code_hash, romfs_hash, icon_hash = (sha256(args.code), sha256(args.romfs), sha256(args.icon))
    exheader = retarget_exheader(args.exheader.read_bytes(), update=update)
    remaster_version = struct.unpack_from("<I", exheader, 0x0C)[0] >> 16
    product = PRODUCT_UPDATE if update else PRODUCT_BASE

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="mc3ds-cia-", dir=args.output.parent) as tmp_name:
        work = Path(tmp_name)
        staged = work / "target.cia"
        exheader_path = work / "target-exheader.bin"
        rsf_path = work / "target.rsf"
        exheader_path.write_bytes(exheader)
        rsf_path.write_text(make_rsf(args.kind, product, remaster_version), encoding="utf-8")
        run_checked([
            str(args.makerom), "-f", "cia", "-o", str(staged),
            "-rsf", str(rsf_path), "-target", "t",
            "-exheader", str(exheader_path), "-code", str(args.code),
            "-romfs", str(args.romfs), "-icon", str(args.icon),
        ], "makerom CIA build")
        if not staged.is_file() or staged.stat().st_size < 0x2020:
            raise RuntimeError("makerom did not produce a valid-sized CIA")
        built = read_identity(staged)
        if built["title_id"] != target:
            raise RuntimeError(
                f"makerom produced title ID {built['title_id']:016X}, expected {target:016X}"
            )
        preserve_versions(staged, source)
        built = read_identity(staged)
        if built["version"] != source["version"] or built["ticket_version"] != source["ticket_version"]:
            raise RuntimeError("Built CIA did not preserve source title/ticket versions")

        verify_exefs = work / "verify-exefs"
        verify_exefs.mkdir()
        verify_exheader = work / "verify-exheader.bin"
        verify_romfs = work / "verify-romfs.bin"
        run_checked([
            str(args.ctrtool), "-v", "-y",
            f"--exefsdir={verify_exefs}", f"--exheader={verify_exheader}",
            f"--romfs={verify_romfs}", str(staged),
        ], "ctrtool output verification")
        output_code = verify_exefs / "code.bin"
        output_icon = verify_exefs / "icon.bin"
        if not output_code.is_file() or not output_icon.is_file() or not verify_exheader.is_file() or not verify_romfs.is_file():
            raise RuntimeError("ctrtool could not extract all rebuilt CIA sections")
        if sha256(output_code) != code_hash or sha256(output_icon) != icon_hash or sha256(verify_romfs) != romfs_hash:
            raise RuntimeError("Rebuilt CIA content differs from the supplied patched components")
        rebuilt_header = verify_exheader.read_bytes()
        if (struct.unpack_from("<Q", rebuilt_header, 0x200)[0] != TARGET_BASE_TITLE_ID or
                struct.unpack_from("<Q", rebuilt_header, 0x1C8)[0] != target or
                struct.unpack_from("<Q", rebuilt_header, 0x230)[0] != TARGET_UNIQUE_ID):
            raise RuntimeError("Rebuilt CIA ExHeader identity does not match the separate title")
        if args.output.exists():
            raise FileExistsError(f"Output appeared during build; refusing to overwrite: {args.output}")
        os.replace(staged, args.output)

    return args.output


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kind", choices=("base", "update"), required=True)
    parser.add_argument("--source-cia", type=Path, required=True, help="original USA base or update CIA")
    parser.add_argument("--code", type=Path, required=True, help="patched code.bin")
    parser.add_argument("--exheader", type=Path, required=True, help="patched source ExHeader")
    parser.add_argument("--romfs", type=Path, required=True, help="extracted original RomFS")
    parser.add_argument("--icon", type=Path, required=True, help="patched SMDH icon.bin")
    parser.add_argument("--makerom", type=Path, required=True)
    parser.add_argument("--ctrtool", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        output = build(args)
        print(f"Verified separate-title CIA: {output}")
        print(f"Title ID: {TARGET_UPDATE_TITLE_ID if args.kind == 'update' else TARGET_BASE_TITLE_ID:016X}")
        print(f"SHA-256: {sha256(output)}")
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
