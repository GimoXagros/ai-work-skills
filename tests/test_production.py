"""Synthetic, account-free media production checks."""
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import wave

SCRIPT = Path(__file__).resolve().parents[1] / "skills/media-review/scripts/production.py"
SPEC = importlib.util.spec_from_file_location("production", SCRIPT)
production = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(production)


class ProductionTests(unittest.TestCase):
    def test_chime_is_one_second_and_cannot_overwrite(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "효과음.wav"
            production.create("sfx", str(path))
            with wave.open(str(path)) as sound:
                self.assertEqual(sound.getnframes(), sound.getframerate())
                self.assertTrue(any(sound.readframes(1000)))
            original = path.read_bytes()
            with self.assertRaises(FileExistsError):
                production.create("sfx", str(path))
            self.assertEqual(path.read_bytes(), original)

    def test_unsafe_outputs(self):
        for value in ("../escape.wav", "https://example.invalid/a.wav", "//host/share.wav",
                      r"\\server\folder\a.wav", "NUL.wav", "file:stream.wav", "audio.exe"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                production.create("sfx", value)

    def test_cost_is_exact_and_never_orders(self):
        with patch.object(production.subprocess, "run") as run:
            result = production.estimate("demo", "draft", "USD", "0.10", "3", "2")
            self.assertEqual(result["maximum"], "0.60")
            self.assertTrue(result["approval_required"])
            self.assertFalse(result["executed"])
            for values in (("NaN", "1", "1"), ("1e4", "3", "1"), ("-1", "1", "1"),
                           ("0", "0", "2"), ("4", "1", "-1"), ("1", "1", "1.5")):
                with self.assertRaises(ValueError):
                    production.estimate("demo", "draft", "CREDITS", *values)
            run.assert_not_called()

    def test_timeout_leaves_no_file(self):
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / "test.mp4"
            with patch.object(production.subprocess, "run",
                              side_effect=subprocess.TimeoutExpired("ffmpeg", 30)):
                with self.assertRaises(subprocess.TimeoutExpired):
                    production.create("sample", str(target))
            self.assertFalse(target.exists())

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "requires FFmpeg")
    def test_preview_decodes_video_and_audio(self):
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / "test & preview.mp4"
            production.create("sample", str(target))
            probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type",
                                    "-of", "json", str(target)], capture_output=True,
                                   check=True, timeout=10)
            self.assertCountEqual([s["codec_type"] for s in json.loads(probe.stdout)["streams"]],
                                  ["video", "audio"])
