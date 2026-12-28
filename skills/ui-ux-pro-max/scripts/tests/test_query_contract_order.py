"""The Query Contract must give one search order for a component bug in a known stack."""
from pathlib import Path

import unittest

RULE = (
    "For a component bug in a known stack, run the `--domain` search "
    "from item 2 first, then `--stack` for implementation details."
)


class QueryOrderTests(unittest.TestCase):
    def test_component_bug_in_known_stack_runs_domain_first(self):
        text = (Path(__file__).resolve().parents[2] / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn(RULE, text)
        self.assertNotIn("add a separate domain search only for a distinct design concern", text)
