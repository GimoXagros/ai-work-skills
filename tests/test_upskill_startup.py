import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
def load(name,path):
    s=importlib.util.spec_from_file_location(name,path)
    m=importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m

setup=load("setup_upskill",ROOT/"setup_upskill.py")
runner=load("startup",ROOT/"tools/upskill/startup.py")
EVENT={"hook_event_name":"SessionStart","source":"startup"}

class StartupTests(unittest.TestCase):
    def test_only_first_run_distinct_day(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)
            self.assertIsNotNone(runner.claim(p,"2026-12-23"))
            self.assertIsNone(runner.claim(p,"2026-12-23"))
            self.assertIsNotNone(runner.claim(p,"2026-12-24"))

    def test_skip_unrelated_events_and_recursive_child(self):
        for source in ("clear","compact","fork"):
            self.assertFalse(runner.should_run(dict(EVENT, source=source),{}))
        self.assertFalse(runner.should_run(dict(EVENT,permission_mode="plan"),{}))
        self.assertFalse(runner.should_run(EVENT,{runner.CHILD_MARKER:"1"}))
        self.assertTrue(runner.should_run(dict(EVENT,source="resume"),{}))

    def test_hook_registration_idempotent_and_preserves_other_hooks(self):
        old={"matcher":"startup","hooks":[{"type":"command","command":"unrelated tool"}]}
        data={"hooks":{"SessionStart":[old],"Stop":[{"hooks":[]}]}}
        a=setup.hook_group("C:/Program Files/Python/python.exe","C:/a/ai-work-skills-upskill/versions/a/startup.py","C:/r","C:/s","C:/codex.exe",True)
        self.assertTrue(setup.merge_hook(data,a))
        self.assertFalse(setup.merge_hook(data,a))
        b=setup.hook_group("C:/Python/python.exe","C:/a/ai-work-skills-upskill/versions/b/startup.py","C:/r","C:/s","C:/codex.exe",True)
        self.assertTrue(setup.merge_hook(data,b))
        self.assertEqual(data["hooks"]["SessionStart"],[old,b])
        self.assertEqual(data["hooks"]["Stop"],[{"hooks":[]}])
        self.assertIn("^(startup|resume)$",a["matcher"])

    def test_child_read_only_status_and_no_retry(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);repo=root/"repo";repo.mkdir();(repo/".git").mkdir()
            exe=root/"codex.exe";exe.touch()
            args=SimpleNamespace(repo=repo,state=root/"state",codex=exe,standalone=False)
            (repo/"skills-lock.json").write_text('{"skills":[{"name":"example"}]}')
            for folder in ("example","backup"):
                doc=root/"skills"/folder/"SKILL.md"
                doc.parent.mkdir(parents=True)
                doc.write_text("---\nname: example\n---\nPRIVATE TEXT")
            def fake(cmd, **kwargs):
                self.assertIn("# Improve System",kwargs["input"])
                self.assertIn('"duplicate_names": {"example": 2}',kwargs["input"])
                self.assertNotIn("PRIVATE TEXT",kwargs["input"])
                self.assertIn("read-only",cmd)
                self.assertIn("never",cmd)
                self.assertTrue(kwargs["env"][runner.CHILD_MARKER])
                self.assertNotIn("--dangerously-bypass-approvals-and-sandbox",cmd)
                self.assertEqual(kwargs["cwd"],repo)
                Path(cmd[cmd.index("--output-last-message")+1]).write_text("설치 일치 1/1 example",encoding="utf-8")
                return SimpleNamespace(returncode=0)
            with patch.object(runner.subprocess,"run",side_effect=fake) as mock:
                self.assertIn("ready",runner.run_review(args,EVENT,{}))
                self.assertIn("CURRENT",runner.run_review(args,EVENT,{}))
                self.assertEqual(mock.call_count,1)
            self.assertEqual(json.loads(next(args.state.glob("runs/*/status.json")).read_text())["status"],"complete")

    def test_no_empty_success(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)
            repo=root/"repo"
            (repo/".git").mkdir(parents=True)
            (repo/"skills-lock.json").write_text('{"skills":[{"name":"example"}]}')
            args=SimpleNamespace(repo=repo,state=root/"state",codex=Path(__file__),standalone=False)
            (root/"skills").mkdir()
            def limited(cmd, **kwargs):
                Path(cmd[cmd.index("--output-last-message")+1]).write_text("Review blocked")
                return SimpleNamespace(returncode=0)
            with patch.object(runner.subprocess,"run",side_effect=limited):
                self.assertIn("failed",runner.run_review(args,EVENT,{}))

if __name__=="__main__":
    unittest.main()
