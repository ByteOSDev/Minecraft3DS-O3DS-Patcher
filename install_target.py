"""Identity and output layout for the isolated Minecraft: Old 3DS Edition build.

This module defines the target identity only. It does not rewrite CIA metadata
or make a patch installable; that requires a verified USA executable profile
and coordinated NCCH, ExHeader, TMD, and ticket identity rewriting.
"""
from pathlib import Path

# Project-specific application title ID (not the retail N3DS title ID).
# Before installation, the builder must verify this ID is not already present
# on the target console.
OLD_3DS_TITLE_ID = "000400000F4D434F"
OLD_3DS_TITLE_NAME = "Minecraft: Old 3DS Edition"
OUTPUT_DIRECTORY = Path("build") / "old-3ds-edition"
OUTPUT_CIA_NAME = "Minecraft-Old-3DS-Edition.cia"
LUMA_TITLE_DIRECTORY = Path("luma") / "titles" / OLD_3DS_TITLE_ID


def validate_source_title_ids(base_title_id: str, update_title_id: str) -> None:
    """Reject anything except the expected North American retail inputs."""
    if base_title_id.upper() != "00040000001B8700":
        raise ValueError("Expected the North American New Nintendo 3DS base title.")
    if update_title_id.upper() != "0004000E001B8700":
        raise ValueError("Expected the North American official update title.")
    if base_title_id.upper() == OLD_3DS_TITLE_ID:
        raise ValueError("Source and isolated target title IDs must differ.")


def output_cia_path(project_root: Path) -> Path:
    """Return the dedicated output path; never overwrite a retail CIA."""
    return project_root / OUTPUT_DIRECTORY / OUTPUT_CIA_NAME


SOURCE_BASE_TITLE_ID = 0x00040000001B8700
SOURCE_UPDATE_TITLE_ID = 0x0004000E001B8700
TARGET_BASE_TITLE_ID = int(OLD_3DS_TITLE_ID, 16)
TARGET_UPDATE_TITLE_ID = 0x0004000E0F4D434F
TARGET_UNIQUE_ID = TARGET_BASE_TITLE_ID & 0xFFFFFF


def retarget_exheader(exheader: bytes, *, update: bool = False) -> bytes:
    """Return an ExHeader copy with all three title identity fields retargeted.

    This is a packaging primitive, not a CIA builder. The caller must still
    rebuild NCCH/TMD/ticket metadata and verify the resulting CIA.
    """
    import struct

    if len(exheader) != 0x800:
        raise ValueError("Expected an 0x800-byte ExHeader")
    app_id = struct.unpack_from("<Q", exheader, 0x200)[0]
    title_id = struct.unpack_from("<Q", exheader, 0x1C8)[0]
    expected_title = SOURCE_UPDATE_TITLE_ID if update else SOURCE_BASE_TITLE_ID
    if title_id != expected_title:
        raise ValueError(
            f"Unexpected source ExHeader title ID: {title_id:016X}; "
            f"expected {expected_title:016X}"
        )
    if app_id != SOURCE_BASE_TITLE_ID:
        raise ValueError("Source ExHeader application ID does not match the USA base title")

    target_title = TARGET_UPDATE_TITLE_ID if update else TARGET_BASE_TITLE_ID
    result = bytearray(exheader)
    struct.pack_into("<Q", result, 0x200, TARGET_BASE_TITLE_ID)
    struct.pack_into("<Q", result, 0x1C8, target_title)
    struct.pack_into("<Q", result, 0x230, TARGET_UNIQUE_ID)
    return bytes(result)
