import importlib.util
import struct
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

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


class CiaBuildOrchestrationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.source = self.root / "source.cia"
        self.code = self.root / "code.bin"
        self.exheader = self.root / "exheader.bin"
        self.romfs = self.root / "romfs.bin"
        self.icon = self.root / "icon.bin"
        self.output = self.root / "out" / "built.cia"
        self.makerom = self.root / "makerom"
        self.ctrtool = self.root / "ctrtool"
        self.source.write_bytes(synthetic_cia(mod.SOURCE_BASE_TITLE_ID, 17, 19))
        self.code.write_bytes(b"patched-code-fixture")
        header = bytearray(0x800)
        struct.pack_into("<Q", header, 0x200, mod.SOURCE_BASE_TITLE_ID)
        struct.pack_into("<Q", header, 0x1C8, mod.SOURCE_BASE_TITLE_ID)
        struct.pack_into("<I", header, 0x0C, 0)
        self.exheader.write_bytes(header)
        self.romfs.write_bytes(b"romfs-fixture")
        self.icon.write_bytes(b"icon-fixture")
        self.makerom.write_bytes(b"mock")
        self.ctrtool.write_bytes(b"mock")
        self.args = mod.argparse.Namespace(
            kind="base", source_cia=self.source, code=self.code,
            exheader=self.exheader, romfs=self.romfs, icon=self.icon,
            makerom=self.makerom, ctrtool=self.ctrtool, output=self.output,
        )

    def tearDown(self):
        self.temp.cleanup()

    def _mock_tools(self, missing=None, corrupt_code=False):
        missing = set(missing or ())

        def fake_run(command, stage):
            if stage == "makerom CIA build":
                staged = Path(command[command.index("-o") + 1])
                staged.write_bytes(synthetic_cia(mod.TARGET_BASE_TITLE_ID, 1, 2))
                return ""
            exefs = Path(next(arg.split("=", 1)[1] for arg in command if arg.startswith("--exefsdir=")))
            exheader = Path(next(arg.split("=", 1)[1] for arg in command if arg.startswith("--exheader=")))
            romfs = Path(next(arg.split("=", 1)[1] for arg in command if arg.startswith("--romfs=")))
            exefs.mkdir(parents=True, exist_ok=True)
            if "code" not in missing:
                (exefs / "code.bin").write_bytes(b"wrong-code" if corrupt_code else self.code.read_bytes())
            if "icon" not in missing:
                (exefs / "icon.bin").write_bytes(self.icon.read_bytes())
            if "exheader" not in missing:
                rebuilt = bytearray(0x800)
                struct.pack_into("<Q", rebuilt, 0x200, mod.TARGET_BASE_TITLE_ID)
                struct.pack_into("<Q", rebuilt, 0x1C8, mod.TARGET_BASE_TITLE_ID)
                struct.pack_into("<Q", rebuilt, 0x230, mod.TARGET_UNIQUE_ID)
                exheader.write_bytes(rebuilt)
            if "romfs" not in missing:
                romfs.write_bytes(self.romfs.read_bytes())
            return ""

        return fake_run

    def test_build_orchestration_succeeds_with_verified_synthetic_outputs(self):
        with patch.object(mod, "run_checked", side_effect=self._mock_tools()):
            result = mod.build(self.args)
        self.assertEqual(result, self.output)
        self.assertTrue(self.output.is_file())
        self.assertEqual(mod.read_identity(self.output)["title_id"], mod.TARGET_BASE_TITLE_ID)

    def test_rejects_wrong_source_cia_before_running_tools(self):
        self.source.write_bytes(synthetic_cia(mod.SOURCE_UPDATE_TITLE_ID))
        with patch.object(mod, "run_checked") as run:
            with self.assertRaisesRegex(ValueError, "Wrong source CIA"):
                mod.build(self.args)
        run.assert_not_called()
        self.assertFalse(self.output.exists())

    def test_refuses_existing_output_before_running_tools(self):
        self.output.parent.mkdir(parents=True)
        self.output.write_bytes(b"keep-existing")
        with patch.object(mod, "run_checked") as run:
            with self.assertRaises(FileExistsError):
                mod.build(self.args)
        run.assert_not_called()
        self.assertEqual(self.output.read_bytes(), b"keep-existing")

    def test_reports_makerom_failure_and_cleans_temporary_directory(self):
        self.output.parent.mkdir(parents=True)
        with patch.object(mod, "run_checked", side_effect=RuntimeError("mock makerom failure")):
            with self.assertRaisesRegex(RuntimeError, "mock makerom failure"):
                mod.build(self.args)
        self.assertFalse(self.output.exists())
        self.assertEqual(list(self.output.parent.glob("mc3ds-cia-*")), [])

    def test_rejects_missing_extracted_output_component(self):
        with patch.object(mod, "run_checked", side_effect=self._mock_tools(missing={"icon"})):
            with self.assertRaisesRegex(RuntimeError, "could not extract all rebuilt CIA sections"):
                mod.build(self.args)
        self.assertFalse(self.output.exists())
        self.assertEqual(list(self.output.parent.glob("mc3ds-cia-*")), [])

    def test_rejects_incorrect_rebuilt_component_hash(self):
        with patch.object(mod, "run_checked", side_effect=self._mock_tools(corrupt_code=True)):
            with self.assertRaisesRegex(RuntimeError, "content differs"):
                mod.build(self.args)
        self.assertFalse(self.output.exists())
        self.assertEqual(list(self.output.parent.glob("mc3ds-cia-*")), [])


if __name__ == "__main__":
    unittest.main()
