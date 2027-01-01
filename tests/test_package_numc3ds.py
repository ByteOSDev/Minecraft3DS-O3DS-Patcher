import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).parents[1]
TOOLS = ROOT / "tools"
sys.path.insert(0, str(TOOLS))

SPEC = importlib.util.spec_from_file_location("package_numc3ds", TOOLS / "package_numc3ds.py")
mod = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(mod)

import merge_ips


def ips_record(offset, data):
    return b"PATCH" + offset.to_bytes(3, "big") + len(data).to_bytes(2, "big") + data + b"EOF"


class PackageNuMCTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.base = self.root / "code.bin"
        self.compat = self.root / "compat.ips"
        self.community = self.root / "community"
        self.community.mkdir()
        (self.community / "romfs" / "numc3ds").mkdir(parents=True)
        (self.community / "romfs" / "numc3ds" / "native.bin").write_bytes(b"module")
        (self.community / "romfs" / "example.bin").write_bytes(b"resource")
        self.base.write_bytes(b"abcdefgh")
        self.compat.write_bytes(ips_record(1, b"XY"))
        (self.community / "code.ips").write_bytes(ips_record(5, b"Z"))
        mod.USA_1919_CODE_SHA256 = mod.sha256(self.base.read_bytes())

    def tearDown(self):
        self.temp.cleanup()

    def test_packages_merged_patch_and_romfs(self):
        output = self.root / "package"
        mod.package(self.base, self.compat, self.community, output)
        title = output / "luma" / "titles" / mod.TARGET_TITLE_ID
        merged = merge_ips.parse_ips((title / "code.ips").read_bytes())
        self.assertEqual(merge_ips.apply_ips(self.base.read_bytes(), merged), b"aXYdeZgh")
        self.assertEqual((title / "romfs" / "numc3ds" / "native.bin").read_bytes(), b"module")
        self.assertTrue((output / "PACKAGE-INFO.txt").is_file())

    def test_package_resolves_only_verified_map_radius_overlap(self):
        offset = mod.MAP_UPDATE_RADIUS_OFFSET
        original = bytearray(offset + 1)
        original[offset] = mod.MAP_UPDATE_RADIUS_ORIGINAL
        self.base.write_bytes(original)
        mod.USA_1919_CODE_SHA256 = mod.sha256(bytes(original))
        self.compat.write_bytes(ips_record(offset, bytes([mod.MAP_UPDATE_RADIUS_USA])))
        (self.community / "code.ips").write_bytes(
            ips_record(offset, bytes([mod.MAP_UPDATE_RADIUS_NUMC3DS]))
        )

        output = self.root / "package-map-radius"
        mod.package(self.base, self.compat, self.community, output)

        title = output / "luma" / "titles" / mod.TARGET_TITLE_ID
        writes = merge_ips.parse_ips((title / "code.ips").read_bytes())
        self.assertEqual(writes[offset], mod.MAP_UPDATE_RADIUS_NUMC3DS)
        self.assertIn("retained NuMC3DS Old-3DS value 0x30", (output / "PACKAGE-INFO.txt").read_text())

    def test_map_radius_overlap_rejects_wrong_original_byte(self):
        offset = mod.MAP_UPDATE_RADIUS_OFFSET
        original = bytearray(offset + 1)
        original[offset] = 0x51
        with self.assertRaisesRegex(ValueError, "unexpected original byte"):
            mod.merge_package_writes(
                bytes(original),
                {offset: mod.MAP_UPDATE_RADIUS_USA},
                {offset: mod.MAP_UPDATE_RADIUS_NUMC3DS},
            )

    def test_map_radius_overlap_rejects_unexpected_patch_values(self):
        offset = mod.MAP_UPDATE_RADIUS_OFFSET
        original = bytearray(offset + 1)
        original[offset] = mod.MAP_UPDATE_RADIUS_ORIGINAL
        with self.assertRaisesRegex(ValueError, "unexpected patch values"):
            mod.merge_package_writes(bytes(original), {offset: 0x19}, {offset: 0x30})

    def test_other_conflicting_address_is_still_rejected(self):
        with self.assertRaisesRegex(ValueError, "Patch conflict"):
            mod.merge_package_writes(b"abcdefgh", {1: ord("X")}, {1: ord("Q")})

    def test_rejects_conflicting_community_patch(self):
        (self.community / "code.ips").write_bytes(ips_record(1, b"Q"))
        output = self.root / "package"
        with self.assertRaisesRegex(ValueError, "Patch conflict"):
            mod.package(self.base, self.compat, self.community, output)
        self.assertFalse(output.exists())

    def test_rejects_empty_compatibility_patch(self):
        self.compat.write_bytes(b"PATCHEOF")
        output = self.root / "package"
        with self.assertRaisesRegex(ValueError, "contains no byte writes"):
            mod.package(self.base, self.compat, self.community, output)
        self.assertFalse(output.exists())

    def test_refuses_existing_output(self):
        output = self.root / "package"
        output.mkdir()
        with self.assertRaises(FileExistsError):
            mod.package(self.base, self.compat, self.community, output)


if __name__ == "__main__":
    unittest.main()
