import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import setup_local_cli as cli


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
