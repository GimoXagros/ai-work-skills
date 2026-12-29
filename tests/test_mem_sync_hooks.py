"""Use isolated fake runtimes and CODEX_HOME. No sync data, keys, network or approval changes."""
import contextlib
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

import install
import setup_mem_sync as setup


class HookTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name).resolve()
        self.source = root / "source"
        self.source.mkdir()
        (self.source / "cli.py").write_text("# synthetic")
        (self.source / "nested").mkdir()
        (self.source / "nested/helper.py").write_text("# helper")
        (self.source / "__pycache__").mkdir()
        (self.source / "__pycache__/ignored.pyc").touch()
        self.home = root / "테스트 O'Brien"
        self.home.mkdir()
        self.state = self.home / "claude-mem-sync"
        self.path = self.home / "hooks.json"
        other = {"hooks": [{"type": "command", "command": "other"}]}
        self.original = {"hooks": {"SessionStart": [other], "SessionEnd": [other], "Stop": [other]}, "keep": True}
        self.path.write_bytes(json.dumps(self.original).encode())
        self.bootstrap = Mock()
        self.run = Mock(return_value=Mock(returncode=0))
        for override in (patch.object(setup, "SOURCE", self.source),
                         patch.dict(sys.modules, {"tools.claude_mem_sync.bootstrap": self.bootstrap}),
                         patch.object(setup.subprocess, "run", self.run),
                         patch.dict(os.environ, {"CODEX_HOME": str(self.home)})):
            override.start()
            self.addCleanup(override.stop)

    def test_idempotent_install_optional_end_uninstall(self):
        before = self.path.read_bytes()
        setup.dispatch(self.home, "install")
        first = json.loads(self.path.read_bytes())
        group = first["hooks"]["SessionStart"][1]
        self.assertEqual(first["hooks"]["SessionEnd"], self.original["hooks"]["SessionEnd"])
        self.assertEqual(group["matcher"], "^(startup|resume)$")
        command = group["hooks"][0]["commandWindows"]
        self.assertIn("O''Brien", command)
        self.assertIn("'-I'", command)
        self.assertTrue(command.endswith("'hook'"))
        self.assertNotIn(str(self.source), command)
        self.bootstrap.ensure_venv.assert_called_once_with(self.state)
        target = self.state / "versions" / setup.version(self.source)
        self.assertTrue((target / "nested/helper.py").is_file())
        self.assertFalse((target / "__pycache__").exists())
        setup.dispatch(self.home, "install")
        backups = list(self.home.glob("integration-backups/*/hooks.json"))
        self.assertEqual(len(backups), 1)
        self.assertEqual(backups[0].read_bytes(), before)
        setup.dispatch(self.home, "install", end=True)
        hooks = json.loads(self.path.read_bytes())["hooks"]
        self.assertEqual(hooks["SessionStart"], first["hooks"]["SessionStart"])
        self.assertTrue(hooks["SessionEnd"][1]["hooks"][0]["command"].endswith("'hook' '--end'"))
        setup.dispatch(self.home, "install")
        self.assertEqual(json.loads(self.path.read_bytes()), first)
        setup.dispatch(self.home, "uninstall")
        self.assertEqual(json.loads(self.path.read_bytes()), self.original)
        self.assertTrue(target.exists())

    def test_manual_commands_use_installed_version_until_reinstall(self):
        setup.dispatch(self.home, "install")
        old = setup.version(self.source)
        (self.source / "nested/helper.py").write_text("# newer")
        with contextlib.redirect_stdout(io.StringIO()) as out:
            setup.dispatch(self.home, "status")
        self.assertIn("differs", out.getvalue())
        setup.dispatch(self.home, "dry-run", ["--example"])
        self.run.assert_called_with([*setup.runtime(self.state, old), "dry-run", "--example"], check=False)
        setup.dispatch(self.home, "install")
        groups = json.loads(self.path.read_bytes())["hooks"]["SessionStart"]
        self.assertEqual(len(groups), 2)
        self.assertIn(setup.version(self.source), groups[1]["hooks"][0]["command"])
        self.assertNotIn(old, groups[1]["hooks"][0]["command"])

    def test_refuse_modified_runtime_or_ambiguous_hooks(self):
        setup.dispatch(self.home, "install")
        original = self.path.read_bytes()
        self.run.reset_mock()
        for change in ("duplicate", "mixed"):
            data = json.loads(original)
            groups = data["hooks"]["SessionStart"]
            if change == "duplicate":
                groups.append(groups[1])
            else:
                groups[1]["hooks"].extend(groups[0]["hooks"])
            self.path.write_bytes(json.dumps(data).encode())
            with self.assertRaises(ValueError):
                setup.dispatch(self.home, "uninstall")
            self.assertEqual(json.loads(self.path.read_bytes()), data)
        self.path.write_bytes(original)
        (self.state / "versions" / setup.version(self.source) / "cli.py").write_text("# edited")
        for action in ("install", "export"):
            with self.assertRaises(ValueError):
                setup.dispatch(self.home, action)
        self.run.assert_not_called()
        self.assertEqual(self.path.read_bytes(), original)

    def test_failed_setup_and_concurrent_edit_do_not_replace_hooks(self):
        original = self.path.read_bytes()
        self.run.return_value.returncode = 5
        self.assertEqual(setup.dispatch(self.home, "install"), 5)
        self.assertEqual(self.path.read_bytes(), original)

        def concurrent(*args, **kwargs):
            self.path.write_bytes(b"{}")
            return Mock(returncode=0)

        self.run.side_effect = concurrent
        with self.assertRaises(RuntimeError):
            setup.dispatch(self.home, "install")
        self.assertEqual(self.path.read_bytes(), b"{}")

    @unittest.skipUnless(os.name == "nt", "Windows launcher")
    def test_setup_and_installer_cli(self):
        share = str(self.home / "share")
        with patch.object(sys, "argv", ["setup_mem_sync.py", "install", "--share", share]):
            self.assertEqual(setup.main(), 0)
        self.assertEqual(self.run.call_args.args[0][-3:], ["install", "--share", share])
        with patch.object(sys, "argv", ["setup_mem_sync.py", "rollback", "--id", "x"]):
            self.assertEqual(setup.main(), 0)
        self.assertEqual(self.run.call_args.args[0][-3:], ["rollback", "--id", "x"])
        self.run.reset_mock()
        common = ["install.py", "--dest", str(self.home / "skills"), "--skill", "improve-system"]
        with patch.object(sys, "argv", common):
            install.main()
        self.run.assert_not_called()
        with patch.object(sys, "argv", [*common, "--mem-sync", "--share", share]):
            install.main()
        self.run.assert_called_once_with([sys.executable, str(install.ROOT / "setup_mem_sync.py"),
                                          "install", "--share", share], check=True)


if __name__ == "__main__":
    unittest.main()
