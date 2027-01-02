#!/usr/bin/env python3
"""Build the isolated Old 3DS base/update CIA pair from local verified inputs.

The USA patcher exports patched base/update components. The update's final code
is rebuilt from the already conflict-checked NuMC3DS package IPS. All outputs
are staged and verified before either final CIA is published.
"""
from __future__ import annotations

import argparse
import hashlib
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from merge_ips import apply_ips, parse_ips  # noqa: E402

EXPECTED_UPDATE_CODE_SHA256 = "7e58f876a531428b484a4a71bdca364413ce86c6bb63250ca375605e41f260f0"
TARGET_TITLE = "000400000F4D434F"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def run(command: list[str], stage: str) -> None:
    result = subprocess.run(command, text=True, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, check=False)
    if result.stdout:
        print(result.stdout, end="" if result.stdout.endswith("\n") else "\n")
    if result.returncode:
        raise RuntimeError(f"{stage} failed with exit code {result.returncode}")


def export_components(patcher: Path, source: Path, output: Path,
                      tools_dir: Path, seeddb: Path | None) -> None:
    command = [str(patcher), str(source), "--tools-dir", str(tools_dir),
               "--export-components", "--output", str(output)]
    if seeddb:
        command.extend(["--seeddb", str(seeddb)])
    run(command, f"USA component export for {source.name}")
    required = ("code.bin", "exheader.bin", "icon.bin", "romfs.bin")
    missing = [name for name in required if not (output / name).is_file()]
    if missing:
        raise RuntimeError(f"USA patcher did not export required components: {', '.join(missing)}")


def extract_original_update_code(ctrtool: Path, update_cia: Path, destination: Path) -> Path:
    exefs = destination / "stock-update-exefs"
    exefs.mkdir(parents=True)
    run([str(ctrtool), "-v", "-y", "-n", "0", f"--exefsdir={exefs}",
         str(update_cia)], "Original USA update extraction")
    code = exefs / "code.bin"
    if not code.is_file():
        raise RuntimeError("ctrtool did not extract the original USA update code.bin")
    actual = sha256(code)
    if actual != EXPECTED_UPDATE_CODE_SHA256:
        raise RuntimeError(
            "The selected update executable is not the verified USA 1.9.19 input: "
            f"{actual}"
        )
    return code


def build_one(kind: str, source: Path, components: Path, code: Path,
              output: Path, tools_dir: Path) -> None:
    run([
        sys.executable, str(ROOT / "tools" / "build_cia.py"),
        "--kind", kind,
        "--source-cia", str(source),
        "--code", str(code),
        "--exheader", str(components / "exheader.bin"),
        "--romfs", str(components / "romfs.bin"),
        "--icon", str(components / "icon.bin"),
        "--makerom", str(tools_dir / ("makerom.exe" if os.name == "nt" else "makerom")),
        "--ctrtool", str(tools_dir / ("ctrtool.exe" if os.name == "nt" else "ctrtool")),
        "--output", str(output),
    ], f"Separate-title {kind} CIA build")


def build_pair(args: argparse.Namespace) -> tuple[Path, Path]:
    for path in (args.base_cia, args.update_cia, args.usa_patcher,
                 args.package, args.tools_dir):
        if not path.exists():
            raise FileNotFoundError(f"Required input does not exist: {path}")
    if not args.usa_patcher.is_file() or not os.access(args.usa_patcher, os.X_OK):
        raise ValueError("USA patcher must be an executable file")
    if not args.base_cia.is_file() or not args.update_cia.is_file():
        raise ValueError("Base and update inputs must both be CIA files")
    if args.base_cia.resolve() == args.update_cia.resolve():
        raise ValueError("Base and update CIA inputs must be different files")

    ctrtool_name = "ctrtool.exe" if os.name == "nt" else "ctrtool"
    makerom_name = "makerom.exe" if os.name == "nt" else "makerom"
    ctrtool, makerom = args.tools_dir / ctrtool_name, args.tools_dir / makerom_name
    if not ctrtool.is_file() or not makerom.is_file():
        raise FileNotFoundError(f"Expected {ctrtool_name} and {makerom_name} in {args.tools_dir}")

    merged_ips = args.package / "luma" / "titles" / TARGET_TITLE / "code.ips"
    if not merged_ips.is_file():
        raise FileNotFoundError(f"Missing merged NuMC3DS package IPS: {merged_ips}")

    args.output_dir.mkdir(parents=True, exist_ok=True)
    final_base = args.output_dir / "Minecraft-Old-3DS-Edition.cia"
    final_update = args.output_dir / "Minecraft-Old-3DS-Edition-Update.cia"
    if final_base.exists() or final_update.exists():
        raise FileExistsError("One or both final CIA outputs already exist; move them before rebuilding.")

    with tempfile.TemporaryDirectory(prefix="mc3ds-gui-build-", dir=args.output_dir) as tmp:
        work = Path(tmp)
        base_parts, update_parts = work / "base-components", work / "update-components"
        base_parts.mkdir()
        update_parts.mkdir()
        export_components(args.usa_patcher, args.base_cia, base_parts, args.tools_dir, args.seeddb)
        export_components(args.usa_patcher, args.update_cia, update_parts, args.tools_dir, args.seeddb)

        original_update_code = extract_original_update_code(ctrtool, args.update_cia, work)
        original_bytes = original_update_code.read_bytes()
        writes = parse_ips(merged_ips.read_bytes())
        if not writes:
            raise RuntimeError("The merged NuMC3DS package IPS contains no byte writes")
        final_update_code = work / "combined-update-code.bin"
        final_update_code.write_bytes(apply_ips(original_bytes, writes))
        if final_update_code.stat().st_size != original_update_code.stat().st_size:
            raise RuntimeError("Merged update IPS unexpectedly changed executable size")

        staged_base = work / final_base.name
        staged_update = work / final_update.name
        build_one("base", args.base_cia, base_parts, base_parts / "code.bin",
                  staged_base, args.tools_dir)
        build_one("update", args.update_cia, update_parts, final_update_code,
                  staged_update, args.tools_dir)
        if not staged_base.is_file() or not staged_update.is_file():
            raise RuntimeError("One or both verified CIA outputs are missing")
        base_hash, update_hash = sha256(staged_base), sha256(staged_update)

        # Both outputs have passed build_cia.py's metadata and content round-trip
        # checks. Publish only after both have completed successfully.
        os.replace(staged_base, final_base)
        try:
            os.replace(staged_update, final_update)
        except Exception:
            final_base.unlink(missing_ok=True)
            raise

    print("Both separate-title CIA files passed structural verification.")
    print(f"Base title:   000400000F4D434F  SHA-256 {base_hash}")
    print(f"Update title: 0004000E0F4D434F  SHA-256 {update_hash}")
    print(f"Output folder: {args.output_dir}")
    print("Original source CIAs were not modified.")
    return final_base, final_update


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-cia", type=Path, required=True)
    parser.add_argument("--update-cia", type=Path, required=True)
    parser.add_argument("--usa-patcher", type=Path, required=True)
    parser.add_argument("--package", type=Path, required=True,
                        help="existing conflict-checked NuMC3DS package folder")
    parser.add_argument("--tools-dir", type=Path, default=ROOT / "tools")
    parser.add_argument("--seeddb", type=Path)
    parser.add_argument("--output-dir", type=Path,
                        default=ROOT / "build" / "old-3ds-edition")
    args = parser.parse_args()
    for name in ("base_cia", "update_cia", "usa_patcher", "package", "tools_dir", "seeddb", "output_dir"):
        value = getattr(args, name)
        if value is not None:
            setattr(args, name, value.expanduser().resolve())
    try:
        build_pair(args)
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
