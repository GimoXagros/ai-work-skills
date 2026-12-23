"""Bounded, local FFmpeg review. All timestamps refer to the source in seconds."""
import argparse
import array
import hashlib
import json
import math
import os
import stat
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import wave

BASE_SHA = "ed3a0b6b1c0edf879ad9b11b1af5a0e6ab5db9205f891f668f8b0e6c6326e34e"
INPUT = ["-protocol_whitelist", "file", "-format_whitelist",
         "mov,matroska,webm,avi,wav,flac,mp3,ogg,mpegts"]
PTS = r"(?m)^frame:\d+\s+pts:\s*-?\d+\s+pts_time:\s*([0-9.e+-]+)$"


class SafeParser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(2, "Invalid arguments. See --help for local options.\n")


def local(value):
    path = Path(value)
    if (value.startswith(("\\", "//")) or ":" in value[len(path.drive):]
            or ".." in path.parts or path.drive.startswith("\\\\")):
        raise ValueError("Use local paths only")
    for folder in reversed(path.absolute().parents):
        if folder.is_symlink() or getattr(folder.lstat(), "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError("Linked parent")
    if path.is_symlink() or (hasattr(path, "is_junction") and path.is_junction()):
        raise ValueError("Linked file")
    resolved = path.resolve()
    if resolved.drive.startswith("\\\\") or resolved.as_posix().startswith("//"):
        raise ValueError("Remote path")
    return resolved


def run(args, timeout=60):
    safe = {"PATH", "SYSTEMROOT", "WINDIR", "USERPROFILE", "HOME", "TEMP", "TMP",
            "LOCALAPPDATA", "APPDATA", "LANG", "LD_LIBRARY_PATH", "SYSTEMDRIVE"}
    env = {k: v for k, v in os.environ.items() if k.upper() in safe}
    return subprocess.run(args, env=env, stdin=subprocess.DEVNULL, capture_output=True,
                          timeout=timeout, check=True, encoding="utf-8", errors="replace")


def speech(audio, offset):
    model = Path.home() / ".cache/whisper/base.pt"
    digest = hashlib.sha256()
    with model.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1048576), b""):
            digest.update(chunk)
    if digest.hexdigest() != BASE_SHA:
        raise ValueError("Unverified base model")
    run([sys.executable, "-I", "-m", "whisper", str(audio), "--language", "ko",
         "--model", str(model), "--word_timestamps", "True", "--device", "cpu", "--fp16", "False", "--threads", "4",
         "--output_dir", str(audio.parent), "--output_format", "json"], timeout=300)
    data = json.loads(audio.with_suffix(".json").read_text(encoding="utf-8"))
    return [dict(kind="speech", time=offset + s["start"], end=offset + s["end"],
                 text=s["text"].strip()) for s in data["segments"]]


def captions(srt, left, right):
    def seconds(t):
        h, m, s, ms = map(int, re.split("[:,]", t))
        return 3600*h + 60*m + s + ms/1000
    for block in srt.strip().split("\n\n"):
        lines = block.splitlines()
        if len(lines) >= 3 and re.fullmatch(r"[\d:,]+ --> [\d:,]+", lines[1]):
            start, end = map(seconds, lines[1].split(" --> "))
            if end > left and start < right:
                yield dict(kind="subtitle", time=max(left, start), end=min(right, end),
                           text="\n".join(lines[2:]))


def analyze(source, work, start, duration, frames, transcribe):
    probe = run(["ffprobe", "-v", "error", *INPUT, "-show_entries",
                 "stream=codec_type,codec_name,start_time:format=duration,start_time", "-of", "json", str(source)])
    info = json.loads(probe.stdout)
    streams = {s["codec_type"] for s in info["streams"]}
    length = float(info["format"]["duration"])
    if not math.isfinite(length):
        raise ValueError("Unknown duration")
    end = min(start + duration, length)
    if end <= start or not streams.intersection({"video", "audio"}):
        raise ValueError("Empty interval")
    events = []
    audio = {"state": "absent"}

    def ff(*args, copy_ts=False):
        return run(["ffmpeg", "-nostdin", "-v", "error", "-xerror", *INPUT,
                    *(["-copyts", "-start_at_zero"] if copy_ts else []),
                    "-ss", str(start), "-t", str(end-start), "-i", str(source), *args])

    if "video" in streams:
        def pictures(select, count, *target):
            # Metadata in diagnostic logs can imitate showinfo lines. Use a dedicated channel.
            filters = ("scale=480:-2," + select + ",metadata=mode=delete,"
                       "metadata=mode=add:key=review:value=1,metadata=mode=print:key=review:file=-")
            result = ff("-map", "0:v:0", "-vf", filters,
                        "-fps_mode", "vfr", "-frames:v", str(count), *target)
            return [round(start + float(t), 6) for t in re.findall(PTS, result.stdout)[:count]]

        cuts = pictures(r"select=gt(scene\,0.30)", 64, "-f", "null", "-")
        events.extend(dict(kind="cut", time=t) for t in cuts if t < end)
        step = (end-start)/frames
        times = pictures(r"select=gte(t\,selected_n*" + str(step) + ")", frames,
                         str(work).replace("%", "%%") + "/frame-%02d.jpg")
        files = sorted(work.glob("frame-*.jpg"))
        if not files or len(files) != len(times):
            raise ValueError("Frame timing mismatch")
        events.extend(dict(kind="frame", time=t, file=p.name) for t, p in zip(times, files))
    sub = next((i for i, s in enumerate(info["streams"])
                if s.get("codec_name") in {"subrip", "ass", "mov_text", "webvtt"}), None)
    if sub is not None:
        # Preserve the start of a cue spanning the seek point. Rebasing it shifts later cues.
        result = ff("-map", f"0:{sub}", "-f", "srt", "-", copy_ts=True)
        events.extend(captions(result.stdout, start, end))
    if "audio" in streams:
        wav = work / "clip.wav"
        # WAV has no start timestamp. Pad late audio to keep speech on the video clock.
        ff("-map", "0:a:0", "-af", "aresample=16000:async=1:first_pts=0",
           "-t", str(end-start), "-ac", "1", "-c:a", "pcm_s16le", str(wav))
        with wave.open(str(wav)) as handle:
            samples = array.array("h", handle.readframes(handle.getnframes()))
        if sys.byteorder == "big":
            samples.byteswap()
        peak = max(map(abs, samples), default=0)
        audio = dict(state="sound" if peak else "silent", peak=peak/32768,
                     rms=math.sqrt(sum(x*x for x in samples)/max(1, len(samples)))/32768)
        if transcribe and peak:
            stream = next(s for s in info["streams"] if s["codec_type"] == "audio")
            first = float(stream.get("start_time", 0)) - float(info["format"].get("start_time", 0))
            for segment in speech(wav, start):
                segment["time"] = round(max(first, segment["time"]), 6)
                if segment["time"] < segment["end"]:
                    events.append(segment)
        wav.unlink()
        wav.with_suffix(".json").unlink(missing_ok=True)
    for event in events:
        if "end" in event:
            event["end"] = min(end, event["end"])
    return dict(start=start, end=end, audio=audio, untrusted_text=True,
                timeline=sorted((e for e in events if start <= e["time"] < end),
                                key=lambda e: e["time"]))


def review(src, dest, start=0, duration=30, frames=6, transcribe=False):
    if not (0 <= start < 1e8 and 0 < duration <= 120 and 1 <= frames <= 24):
        raise ValueError("Outside review budget")
    source, output = local(src), local(dest)
    if not source.is_file() or output.exists():
        raise ValueError("Expected regular file and new output directory")
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        work = Path(temp)
        report = analyze(source, work, start, duration, frames, transcribe)
        (work / "timeline.json").write_text(json.dumps(report, ensure_ascii=False, indent=2),
                                            encoding="utf-8")
        output.mkdir()
        for file in work.iterdir():
            file.rename(output / file.name)


if __name__ == "__main__":
    parser = SafeParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("src")
    parser.add_argument("dest")
    parser.add_argument("--start", type=float, default=0)
    parser.add_argument("--duration", type=float, default=30)
    parser.add_argument("--frames", type=int, default=6)
    parser.add_argument("--transcribe", action="store_true")
    try:
        review(**vars(parser.parse_args()))
    except subprocess.TimeoutExpired:
        sys.exit("Local processing timed out")
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError, wave.Error):
        sys.exit("Review failed. Check local paths, interval, codecs, dependencies and model.")
