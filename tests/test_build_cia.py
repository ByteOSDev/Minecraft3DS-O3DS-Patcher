import importlib.util
import struct
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).parents[1]
SPEC = importlib.util.spec_from_file_location("build_cia", ROOT / "tools" / "build_cia.py")
mod = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(mod)


def synthetic_cia(title_id: int, version: int = 9408, ticket_version: int = 9408) -> bytes:
    cert_size = 0
    ticket_size = 0x2E8
    tmd_size = 0x2E0
    cert_offset = mod.align64(0x2020)
    ticket_offset = mod.align64(cert_offset + cert_size)
    tmd_offset = mod.align64(ticket_offset + ticket_size)
    content_offset = mod.align64(tmd_offset + tmd_size)
    data = bytearray(content_offset)
    struct.pack_into("<I", data, 0, 0x2020)
    struct.pack_into("<III", data, 8, cert_size, ticket_size, tmd_size)
    ticket = bytearray(ticket_size)
    tmd = bytearray(tmd_size)
    struct.pack_into(">I", ticket, 0, 0x10003)
    struct.pack_into(">I", tmd, 0, 0x10003)
    struct.pack_into(">Q", ticket, 0x240 + 0x9C, title_id)
    struct.pack_into(">H", ticket, 0x240 + 0xA6, ticket_version)
    struct.pack_into(">Q", tmd, 0x240 + 0x4C, title_id)
    struct.pack_into(">H", tmd, 0x240 + 0x9C, version)
    data[ticket_offset:ticket_offset + ticket_size] = ticket
    data[tmd_offset:tmd_offset + tmd_size] = tmd
    return bytes(data)


class SeparateCiaBuilderTests(unittest.TestCase):
    def test_rsf_uses_distinct_base_identity(self):
        rsf = mod.make_rsf("base", mod.PRODUCT_BASE, 0)
        self.assertIn("ProductCode: KTR-P-MC3O", rsf)
        self.assertIn("UniqueId: 0x4D434F", rsf)
        self.assertIn("Title: Minecraft Old 3DS Edition", rsf)
        self.assertIn("Category: Application", rsf)

    def test_rsf_uses_patch_category_for_update(self):
        rsf = mod.make_rsf("update", mod.PRODUCT_UPDATE, 9408)
        self.assertIn("ProductCode: KTR-U-MC3O", rsf)
        self.assertIn("Category: Patch", rsf)
        self.assertIn("TargetCategory: Application", rsf)
        self.assertIn("RemasterVersion: 9408", rsf)

    def test_reads_source_title_and_ticket_identity(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "source.cia"
            path.write_bytes(synthetic_cia(mod.SOURCE_UPDATE_TITLE_ID))
            result = mod.read_identity(path)
            self.assertEqual(result["title_id"], mod.SOURCE_UPDATE_TITLE_ID)
            self.assertEqual(result["version"], 9408)
            self.assertEqual(result["ticket_version"], 9408)

    def test_rejects_mismatched_ticket_identity(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.cia"
            data = bytearray(synthetic_cia(mod.SOURCE_BASE_TITLE_ID))
            ticket_offset = mod.align64(0x2020)
            struct.pack_into(">Q", data, ticket_offset + 0x240 + 0x9C, mod.TARGET_BASE_TITLE_ID)
            path.write_bytes(data)
            with self.assertRaisesRegex(ValueError, "ticket and TMD"):
                mod.read_identity(path)

    def test_retargeted_exheader_has_separate_title_ids(self):
        source = bytearray(0x800)
        struct.pack_into("<Q", source, 0x200, mod.SOURCE_BASE_TITLE_ID)
        struct.pack_into("<Q", source, 0x1C8, mod.SOURCE_BASE_TITLE_ID)
        result = mod.retarget_exheader(bytes(source))
        self.assertEqual(struct.unpack_from("<Q", result, 0x200)[0], mod.TARGET_BASE_TITLE_ID)
        self.assertEqual(struct.unpack_from("<Q", result, 0x1C8)[0], mod.TARGET_BASE_TITLE_ID)
        self.assertEqual(struct.unpack_from("<Q", result, 0x230)[0], mod.TARGET_UNIQUE_ID)


if __name__ == "__main__":
    unittest.main()
