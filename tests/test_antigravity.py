"""Offline tests only. Never use the operator's agy installation or identity."""
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills/antigravity-consult/scripts/consult.py"
spec = importlib.util.spec_from_file_location("consult", SCRIPT)
agy = importlib.util.module_from_spec(spec)
spec.loader.exec_module(agy)

BUCKET = {"id": "gemini-weekly", "window": "weekly", "remaining_fraction": 0.8, "description": "Weekly"}
GROUP = {"name": "Gemini Models", "buckets": [BUCKET]}
REPORT = {"status": "SUCCESS", "command": {"name": "usage", "data": {"groups": [GROUP]}}}
FREE = json.dumps(REPORT)
MODELS = "gemini-helium-low\tGemini Helium (Low)\ngemini-4-hydrogen-high"
INIT = '{"event":"init","init":{"permission_mode":"strict","model":"gemini-helium-low"}}'
STEP = '{"event":"step_update","step_update":{"step_type":"agent_response","state":"DONE"}}'
FINAL = '{"event":"result","result":{"status":"SUCCESS","num_turns":1,"response":"공개 의견"}}'
OK = "\n".join([INIT, STEP.replace("DONE", "ACTIVE"), STEP, FINAL])


class ConsultTests(unittest.TestCase):
    def setUp(self):
        profile = tempfile.TemporaryDirectory()
        self.addCleanup(profile.cleanup)
        self.home = Path(profile.name)
        homes = patch.object(agy.Path, "home", return_value=self.home)
        homes.start()
        self.addCleanup(homes.stop)

    def test_preview_and_approval(self):
        with patch.object(agy, "verified_binary", return_value="agy") as binary, \
                patch.object(agy, "invoke") as invoke, patch("sys.stderr", io.StringIO()):
            with patch("sys.stdin", io.StringIO("공개 질문\n")):
                self.assertFalse(agy.main([])["sent"])
                with self.assertRaisesRegex(agy.Stop, "interactive_only"):
                    agy.main(["--send"])
            binary.assert_not_called()
            with patch("sys.stdin", io.StringIO("public question\nNO\n")) as reader:
                reader.isatty = lambda: True
                with self.assertRaisesRegex(agy.Stop, "not_approved"):
                    agy.main(["--send"])
            with self.assertRaisesRegex(agy.Stop, "invalid_arguments"):
                agy.main(["--model", "another"])
            invoke.assert_not_called()

    def test_reject_sensitive_data(self):
        for value in ["", "x" * 2001, "a@b", "https://example.org", "C:\\example", "../file",
                      "'/etc/example'", "a\u2028b", "비밀번호", "GEMINI_API_KEY=fake",
                      "ACCESS_TOKEN=fake", "GOOGLE_APPLICATION_CREDENTIALS=test", "a" * 50]:
            with self.subTest(value=value[:25]), patch("sys.stdin", io.StringIO(value)):
                with self.assertRaisesRegex(agy.Stop, "unsafe_input"):
                    agy.main([])
        with self.assertRaisesRegex(agy.Stop, "sensitive_result"):
            agy.answer(OK.replace("공개 의견", "API_KEY=fake"))

    def test_one_public_request(self):
        with patch.dict(os.environ, {"GEMINI_API_KEY": "fake", "HTTPS_PROXY": "fake",
                                     "GOOGLE_APPLICATION_CREDENTIALS": "fake"}), \
                patch.object(agy, "invoke", side_effect=["", FREE, MODELS, OK]) as invoke:
            answer = agy.consult("agy", "공개 질문")
        self.assertEqual(answer, {"status": "ok", "untrusted_advice": "공개 의견"})
        login, usage, models, send = invoke.call_args_list
        self.assertEqual(login.args[0], ["agy", "login", "--status"])
        self.assertEqual(usage.args[0], ["agy", "usage", "--json"])
        argv, cwd, env, data, timeout = send.args
        self.assertFalse(cwd.exists())
        self.assertEqual(models.args[0], ["agy", "models"])
        self.assertEqual(Path(env["TMP"]), cwd.parent)
        self.assertEqual(Path(env["USERPROFILE" if os.name == "nt" else "HOME"]), self.home)
        self.assertNotIn("fake", env.values())
        self.assertNotIn("공개 질문", str(argv))
        self.assertIn("공개 질문", json.loads(data)["message"]["content"])
        self.assertEqual(timeout, 55)
        for flag in ("--sandbox", "--no-server", "--disable-slash-commands"):
            self.assertIn(flag, argv)
        self.assertEqual(argv[argv.index("--model") + 1], "gemini-helium-low")
        policy = json.loads(argv[argv.index("--settings") + 1])
        self.assertIs(policy["useG1Credits"], False)
        self.assertEqual(policy["toolPermission"], "strict")
        self.assertEqual(policy["agentMode"], "")
        self.assertNotIn("--mode", argv)
        for action in ("command", "read_file", "write_file", "mcp", "read_url", "execute_url"):
            self.assertIn(action + "(*)", policy["permissions"]["deny"])

    def test_preflight_stop(self):
        for report in ["{}", "null", '{"tier":"unknown"}', '{"plan":"Free"}',
                       FREE.replace("weekly", "monthly"), FREE.replace("0.8", "0"),
                       FREE.replace("0.8", "true"), FREE.replace("0.8", "NaN"),
                       FREE.replace("Gemini Models", "Pro"), FREE.replace("0.8", "1.1"),
                       json.dumps(dict(REPORT, autoRecharge=True)),
                       json.dumps(dict(REPORT, response="Paid plan")),
                       json.dumps(dict(REPORT, command={"name":"usage", "data":{"groups":[GROUP, GROUP]}})),
                       '{"error":"RESOURCE_EXHAUSTED"}']:
            with self.subTest(report=report), patch.object(agy, "invoke", side_effect=["", report]) as run:
                with self.assertRaises(agy.Stop):
                    agy.consult("agy", "public")
                self.assertEqual(run.call_count, 2)
        for models in ["", MODELS + "\\ngemini-neon", "unknown"]:
            with patch.object(agy, "invoke", side_effect=["", FREE, models]) as run:
                with self.assertRaisesRegex(agy.Stop, "not_free"):
                    agy.consult("agy", "public")
                self.assertEqual(run.call_count, 3)

    def test_reject_custom_hook_mcp_and_credit_settings(self):
        for name, data in [("config/hooks.json", "{}"), ("config/mcp_config.json", '{"servers":["example"]}'),
                           ("antigravity-cli/settings.json", '{"useG1Credits":true}')]:
            path = self.home / ".gemini" / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(data)
            with patch.object(agy, "invoke") as run, self.assertRaisesRegex(agy.Stop, "profile_not_clean"):
                agy.consult("agy", "public")
            run.assert_not_called()
            path.unlink()

    def test_workspace_stop(self):
        def dirty(args, cwd, *rest):
            (cwd / "unexpected").touch()
            return ""
        with patch.object(agy, "invoke", side_effect=dirty) as run:
            with self.assertRaisesRegex(agy.Stop, "workspace_changed"):
                agy.consult("agy", "public")
            self.assertEqual(run.call_count, 1)

    def test_auth_or_timeout_never_retried(self):
        for calls in [[agy.Stop("authentication_required")], ["", FREE, MODELS, agy.Stop("timeout")]]:
            with patch.object(agy, "invoke", side_effect=calls) as run:
                with self.assertRaises(agy.Stop):
                    agy.consult("agy", "public")
                self.assertEqual(run.call_count, len(calls))

    def test_reject_corrupt_or_active_streams(self):
        for value in ["", "null", "{", '{"event":"result","result":null}', OK + "\n" + FINAL,
                      OK.replace("strict", "always-proceed"), OK.replace("strict", "request-review"), OK.replace("SUCCESS", "ERROR"),
                      OK.replace("agent_response", "tool_call"), OK.replace("DONE", "FAILED"),
                      OK.replace('"status":', '"tool_info":{},"status":'),
                      OK.replace('"status":', '"status":"ERROR","status":'),
                      OK.replace(":1,", ":true,"), OK.replace(":1,", ":NaN,")]:
            with self.subTest(value=value[-50:]), self.assertRaises(agy.Stop):
                agy.answer(value)
        for status, reason in [("RESOURCE_EXHAUSTED", "quota"), ("TIMEOUT", "timeout")]:
            with self.assertRaisesRegex(agy.Stop, reason):
                agy.answer(OK.replace("SUCCESS", status))

    def test_local_process_limits_and_redaction(self):
        with tempfile.TemporaryDirectory() as tmp:
            for code, reason in [
                ("import time; time.sleep(10)", "timeout"),
                ("import sys; print('fake diagnostic',file=sys.stderr)", "cli_error"),
                ("import sys; print('429 fake'); sys.exit(1)", "quota"),
                ("print('x'*1100000)", "output_limit"),
            ]:
                start = time.monotonic()
                with self.subTest(reason=reason), self.assertRaises(agy.Stop) as exc:
                    agy.invoke([sys.executable, "-I", "-c", code], tmp, agy.environment(tmp),
                               timeout=0.5 if reason == "timeout" else 5)
                self.assertEqual(str(exc.exception), reason)
                self.assertLess(time.monotonic() - start, 8)

    def test_inherited_pipe_cannot_extend_timeout(self):
        with tempfile.TemporaryDirectory() as tmp:
            late = Path(tmp) / "late"
            orphan = "import time; time.sleep(2); open('late','w').close()"
            parent = ("import subprocess,sys; subprocess.Popen([sys.executable,'-I','-c',"
                      + repr(orphan) + "])")
            start = time.monotonic()
            with self.assertRaisesRegex(agy.Stop, "timeout"):
                agy.invoke([sys.executable, "-I", "-c", parent], tmp, agy.environment(tmp), timeout=0.8)
            self.assertLess(time.monotonic() - start, 2)
            time.sleep(2)
            self.assertFalse(late.exists())

    def test_success_stops_descendants_with_redirected_streams(self):
        with tempfile.TemporaryDirectory() as tmp:
            orphan = "import time; time.sleep(1); open('late','w').close()"
            parent = ("import subprocess as s,sys; s.Popen([sys.executable,'-I','-c',"
                      + repr(orphan) + "],stdin=s.DEVNULL,stdout=s.DEVNULL,stderr=s.DEVNULL); print('ok')")
            result = agy.invoke([sys.executable, "-I", "-c", parent], tmp, agy.environment(tmp))
            self.assertEqual(result.strip(), "ok")
            time.sleep(1.5)
            self.assertFalse((Path(tmp) / "late").exists())

    def test_no_path_fallback(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"LOCALAPPDATA": tmp}), \
                patch.object(agy.Path, "home", return_value=Path(tmp)), \
                patch.object(agy.platform, "machine", return_value="x86_64"):
            for system, path in [("Linux", ".local/bin/agy"), ("Windows", "agy/bin/agy.exe")]:
                binary = Path(tmp) / path
                binary.parent.mkdir(parents=True)
                binary.write_text("fake")
                with patch.object(agy.platform, "system", return_value=system), \
                        self.assertRaisesRegex(agy.Stop, "unverified_cli"):
                    agy.main(["--check"])

    def test_offline_install_update(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "skills"
            cmd = [sys.executable, str(ROOT / "install.py"), "--offline", "--dest", str(dest),
                   "--skill", "antigravity-consult"]
            script = dest / "antigravity-consult/scripts/consult.py"
            for i in range(3):
                if i == 2:
                    script.write_text("previous")
                subprocess.run(cmd, cwd=ROOT, check=True, capture_output=True, timeout=25)
                self.assertEqual(script.read_bytes(), SCRIPT.read_bytes())
            backups = list(Path(tmp).glob("skill-backups/*/antigravity-consult/scripts/consult.py"))
            self.assertEqual([p.read_text() for p in backups], ["previous"])
            preview = subprocess.run([sys.executable, "-I", str(script)], input=b"public\n",
                                     capture_output=True, check=True, timeout=10)
            self.assertFalse(json.loads(preview.stdout)["sent"])
