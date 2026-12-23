"""Create a local test chime or preview, or calculate a quote without ordering."""
import argparse
from decimal import Decimal
import io
import json
import math
import os
import stat
from pathlib import Path, PureWindowsPath
import re
import struct
import subprocess
import wave


class SafeParser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(2, "Invalid arguments. See --help for local options.\n")


def chime():
    rate = 24000
    data = io.BytesIO()
    with wave.open(data, "wb") as out:
        out.setparams((1, 2, rate, 0, "NONE", ""))
        samples = bytearray()
        for i in range(rate):
            t = i / rate
            tone = math.sin(math.tau * 660 * t) + 0.5 * math.sin(math.tau * 990 * t)
            samples.extend(struct.pack("<h", round(12000 * tone * math.exp(-9 * t))))
        out.writeframes(samples)
    return data.getvalue()


def sample():
    def ffmpeg(args, data):
        return subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-xerror", *args],
                              input=data, capture_output=True, check=True, timeout=30,
                              env={k: v for k, v in os.environ.items() if k != "FFREPORT"}).stdout

    video = ffmpeg(["-f", "lavfi", "-i", "testsrc2=s=360x640:r=24:d=1",
                    "-f", "wav", "-i", "pipe:0", "-map", "0:v", "-map", "1:a",
                    "-c:v", "mpeg4", "-c:a", "aac", "-movflags", "frag_keyframe+empty_moov",
                    "-f", "mp4", "pipe:1"], chime())
    ffmpeg(["-protocol_whitelist", "pipe", "-f", "mov", "-i", "pipe:0",
            "-map", "0:v", "-map", "0:a", "-f", "null", "-"], video)
    return video


def create(command, output):
    path = Path(output)
    windows = PureWindowsPath(output)
    suffix = ".wav" if command == "sfx" else ".mp4"
    if (path.suffix.lower() != suffix or output.startswith(("//", "\\"))
            or ":" in os.path.splitdrive(output)[1] or ".." in windows.parts
            or any(re.fullmatch(r"(?i)CON|PRN|AUX|NUL|CONIN[$]|CONOUT[$]|(?:COM|LPT)[0-9¹²³]",
                                part.split(".")[0].strip()) for part in windows.parts)):
        raise ValueError("invalid local output")
    for folder in reversed(path.absolute().parents):
        if folder.is_symlink() or getattr(folder.lstat(), "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError("linked directory")
    data = chime() if command == "sfx" else sample()
    with path.open("xb") as out:
        out.write(data)


def estimate(provider, model, currency, unit, quantity, attempts):
    if (not all(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._/-]{0,63}", token)
                for token in (provider, model))
            or not re.fullmatch(r"[A-Z]{3}|CREDITS", currency)
            or not re.fullmatch(r"[0-9]{1,9}(?:\.[0-9]{1,8})?", unit)
            or not all(re.fullmatch(r"[1-9][0-9]{0,4}", n) for n in (quantity, attempts))):
        raise ValueError("invalid quote")
    maximum = Decimal(unit) * int(quantity) * int(attempts)
    return dict(provider=provider, model=model, currency=currency, unit=unit,
                quantity=int(quantity), attempts=int(attempts), maximum=format(maximum, "f"),
                approval_required=True, executed=False)


def main():
    parser = SafeParser(description=__doc__, allow_abbrev=False)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("sfx", "sample"):
        commands.add_parser(name).add_argument("output")
    quote = commands.add_parser("estimate")
    for field in ("provider", "model", "currency", "unit", "quantity", "attempts"):
        quote.add_argument(field)
    args = parser.parse_args()
    try:
        if args.command == "estimate":
            print(json.dumps(estimate(args.provider, args.model, args.currency,
                                      args.unit, args.quantity, args.attempts)))
        else:
            create(args.command, args.output)
    except (OSError, ValueError, subprocess.SubprocessError):
        parser.error("Check the quote, a new local output path or the FFmpeg installation.")


if __name__ == "__main__":
    main()
