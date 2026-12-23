import hashlib
import json
from pathlib import Path
import sqlite3
import tempfile
from contextlib import closing
import unittest
from unittest.mock import patch

import setup_local_cli as cli
from verify_hook_trust import recent_samples


class CliPinTests(unittest.TestCase):
    def test_cli_and_native_packages_share_the_exact_release(self):
        folder = cli.ROOT / 'tools/cli'
        version = json.loads((folder / 'package.json').read_text())['dependencies']['@openai/codex']
        packages = json.loads((folder / 'package-lock.json').read_text())['packages']
        self.assertRegex(version, r'^\d+\.\d+\.\d+$')
        self.assertEqual(packages['']['dependencies']['@openai/codex'], version)
        wrapper = packages['node_modules/@openai/codex']
        self.assertEqual(wrapper['version'], version)
        self.assertIn('@openai/codex-win32-x64', wrapper['optionalDependencies'])
        for name, spec in wrapper['optionalDependencies'].items():
            native = packages['node_modules/' + name]
            expected = version + '-' + name.removeprefix('@openai/codex-')
            self.assertEqual(spec, 'npm:@openai/codex@' + expected)
            self.assertEqual(native['version'], expected)
            self.assertTrue(native['integrity'].startswith('sha512-'))


class TimingTests(unittest.TestCase):
    def test_failures_are_scoped_and_reset_by_success(self):
        with closing(sqlite3.connect(":memory:")) as db:
            db.execute("CREATE TABLE logs(id INTEGER PRIMARY KEY, target, ts, thread_id, feedback_log_body)")
            def add(ts, thread, event, status):
                body = f'event="{event}" source="plugin" plugin="ponytail" status={status}'
                db.execute("INSERT INTO logs VALUES(NULL,'codex_hook_timing',?,?,?)", (ts, thread, body))
            for ts, thread in enumerate(["old", "a", "a", "b"]):
                add(ts, thread, "SessionStart", "Failed failed=true")
            add(4, "c", "SubagentStart", "Completed failed=false")
            key = ("ponytail", "SessionStart")
            self.assertEqual(recent_samples(db, 1)[key]["streak"], {"a", "b"})
            add(5, "d", "SessionStart", "Completed failed=false")
            item = recent_samples(db, 1)[key]
            self.assertEqual((item["total"], item["failures"], item["streak"]), (4, 3, set()))


class HookProfileTests(unittest.TestCase):
    def test_checked_merge_preserves_other_hooks_and_is_repeatable(self):
        data = json.dumps({'hooks': {'SessionStart': [{'hooks': [
            {'type': 'command', 'command': 'claude-mem test'}]}]}}).encode()
        with tempfile.TemporaryDirectory() as folder, patch.object(
                cli, 'HOOK_SHA256', hashlib.sha256(data).hexdigest()):
            home = Path(folder)
            config = home / 'hooks.json'
            original = b'{"hooks":{"SessionStart":[{"hooks":[]}]}}'
            config.write_bytes(original)
            with self.assertRaisesRegex(ValueError, 'Unexpected'):
                cli.merge_memory_hooks(home, data + b' ')
            self.assertEqual(config.read_bytes(), original)
            cli.merge_memory_hooks(home, data)
            cli.merge_memory_hooks(home, data)
            self.assertEqual(len(json.loads(config.read_bytes())['hooks']['SessionStart']), 2)
            backups = list(home.glob('integration-backups/*/hooks.json'))
            self.assertEqual([p.read_bytes() for p in backups], [original])
            changed = config.read_bytes().replace(b'test', b'other')
            config.write_bytes(changed)
            with self.assertRaisesRegex(ValueError, 'differ'):
                cli.merge_memory_hooks(home, data)
            self.assertEqual(config.read_bytes(), changed)
