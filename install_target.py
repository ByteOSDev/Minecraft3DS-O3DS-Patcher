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
