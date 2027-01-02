import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import build_from_gui


class GuiWorkflowTests(unittest.TestCase):
    def test_update_extraction_rejects_unrecognized_executable_hash(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            cia = root / "update.cia"
            cia.write_bytes(b"synthetic")
            def fake_run(command, **kwargs):
                exefs_arg = next(item for item in command if item.startswith("--exefsdir="))
                exefs = Path(exefs_arg.split("=", 1)[1])
                (exefs / "code.bin").write_bytes(b"not-the-tested-executable")
                class Result:
                    returncode = 0
                    stdout = ""
                return Result()
            with patch.object(build_from_gui.subprocess, "run", side_effect=fake_run):
                with self.assertRaisesRegex(RuntimeError, "not the verified USA 1.9.19"):
                    build_from_gui.extract_original_update_code(
                        root / "ctrtool", cia, root
                    )

    def test_build_pair_refuses_existing_final_output_before_running_tools(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            base = root / "base.cia"
            update = root / "update.cia"
            patcher = root / "mc3ds-patcher"
            tools = root / "tools"
            package = root / "package"
            tools.mkdir()
            (tools / "ctrtool").write_bytes(b"tool")
            (tools / "makerom").write_bytes(b"tool")
            package.mkdir()
            base.write_bytes(b"base")
            update.write_bytes(b"update")
            patcher.write_bytes(b"patcher")
            patcher.chmod(0o755)
            (package / "luma" / "titles" / build_from_gui.TARGET_TITLE).mkdir(parents=True)
            (package / "luma" / "titles" / build_from_gui.TARGET_TITLE / "code.ips").write_bytes(b"PATCH")
            output = root / "out"
            output.mkdir()
            (output / "Minecraft-Old-3DS-Edition.cia").write_bytes(b"keep")
            args = type("Args", (), {
                "base_cia": base, "update_cia": update, "usa_patcher": patcher,
                "package": package, "tools_dir": tools, "output_dir": output,
                "seeddb": None,
            })()
            with patch.object(build_from_gui.subprocess, "run") as run_mock:
                with self.assertRaises(FileExistsError):
                    build_from_gui.build_pair(args)
                run_mock.assert_not_called()


if __name__ == "__main__":
    unittest.main()
