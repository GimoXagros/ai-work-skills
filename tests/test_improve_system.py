"""Synthetic evidence only: no conversation or account access."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills/improve-system/scripts/summarize_patterns.py"
SPEC = importlib.util.spec_from_file_location("summarize_patterns", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)

def row(role, case, pattern, kind):
    return json.dumps(dict(role=role, case_id=case, pattern_id=pattern, kind=kind))

class ImprovementTests(unittest.TestCase):
    def test_dedupe_role_threshold_and_boundary(self):
        lines = [row("user", "a", "format", "correction"),
                 row("user", "a", "format", "correction"),
                 row("assistant", "b", "format", "correction"),
                 row("user", "a", "resize", "manual-work"),
                 row("user", "b", "resize", "manual-work"),
                 row("user", "c", "resize", "manual-work"),
                 row("user", "a", "approval", "boundary"),
                 row("user", "b", "approval", "boundary")]
        groups = {r["pattern_id"]: r for r in MODULE.summarize(lines)}
        self.assertEqual(groups["format"]["distinct_cases"], 1)
        self.assertFalse(groups["format"]["candidate"])
        self.assertTrue(groups["resize"]["candidate"])
        self.assertTrue(groups["approval"]["boundary_review_only"])

    def test_distinct_corrections_and_questions(self):
        for kind in ("correction", "question"):
            lines = [row("user", "a", "p", kind), row("user", "b", "p", kind)]
            self.assertTrue(MODULE.summarize(lines)[0]["candidate"])

    def test_fail_closed_on_raw_evidence_or_conflicting_labels(self):
        for lines in [[json.dumps({"role":"user","text":"private data"})],
                      [row("user","a","https://private.example","correction")],
                      [row("user","a","p","correction"),row("user","b","p","manual-work")]]:
            with self.subTest(lines=lines), self.assertRaisesRegex(ValueError, "Invalid anonymized record"):
                MODULE.summarize(lines)

    def test_clean_selective_install_and_cli(self):
        with tempfile.TemporaryDirectory() as temp:
            dest = Path(temp) / "skills"
            cmd = [sys.executable, str(ROOT/"install.py"), "--offline", "--dest", str(dest),
                   "--skill", "improve-system"]
            result = subprocess.run(cmd, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual([p.name for p in dest.iterdir()], ["improve-system"])
            entry = dest/"improve-system/SKILL.md"
            self.assertEqual(entry.read_bytes(), (ROOT/"skills/improve-system/SKILL.md").read_bytes())
            fixture = Path(temp)/"records.jsonl"
            fixture.write_text(row("user","a","format","correction")+"\n"+row("user","b","format","correction")+"\n")
            result = subprocess.run([sys.executable, str(dest/"improve-system/scripts/summarize_patterns.py"),
                                     str(fixture)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue(json.loads(result.stdout)[0]["candidate"])
            repeat = subprocess.run(cmd, capture_output=True, text=True)
            self.assertEqual(repeat.returncode, 0, repeat.stderr)
            self.assertIn("CURRENT: improve-system", repeat.stdout)

if __name__ == "__main__":
    unittest.main()
