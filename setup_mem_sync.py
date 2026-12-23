"""Opt-in local Claude-Mem sync for Windows Codex. Trust managed hooks in /hooks."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from install import inventory
from setup_upskill import atomic_write, get_home, ps_quote

SOURCE = Path(__file__).resolve().parent / "tools/claude_mem_sync"
MARK = "AIWorkSkills Claude-Mem sync"
EVENTS = ("SessionStart", "SessionEnd")


def version(folder):
    files = inventory(folder)
    if "cli.py" not in files:
        raise ValueError("Claude-Mem sync runtime missing. Reinstall from a complete checkout.")
    return hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest()[:16]


def runtime(state, digest):
    return [str(state / "venv/Scripts/python.exe"), "-I",
            str(state / "versions" / digest / "cli.py"), "--state", str(state)]


def hook_group(state, digest, event):
    args = [*runtime(state, digest), "hook"]
    if event == "SessionEnd":
        args.append("--end")
    command = "& " + " ".join(map(ps_quote, args))
    group = {"hooks": [{"type": "command", "command": command, "commandWindows": command,
                        "async": True, "timeout": 60, "statusMessage": MARK}]}
    if event == "SessionStart":
        group["matcher"] = "^(startup|resume)$"
    return group


def read_hooks(path, state):
    if path.is_symlink():
        raise ValueError("Refusing linked hooks.json.")
    original = path.read_bytes() if path.exists() else None
    data = json.loads(original) if original is not None else {}
    if not isinstance(data, dict) or not isinstance(data.setdefault("hooks", {}), dict):
        raise ValueError("Invalid hooks.json.")
    owned = {}
    for event in EVENTS:
        groups = data["hooks"].get(event, [])
        if not isinstance(groups, list):
            raise ValueError(f"Invalid {event} groups.")
        for index, group in enumerate(groups):
            if not isinstance(group, dict) or not isinstance(group.get("hooks"), list):
                raise ValueError(f"Invalid {event} hook group.")
            for handler in group["hooks"]:
                if not isinstance(handler, dict):
                    raise ValueError(f"Invalid {event} handler.")
                if handler.get("statusMessage") != MARK:
                    continue
                match = re.search(r"[/\\]versions[/\\]([a-f0-9]{16})[/\\]cli\.py'", str(handler.get("command")))
                if event in owned or not match or group != hook_group(state, match[1], event):
                    raise ValueError(f"Review duplicate or modified {event} Claude-Mem sync hooks manually.")
                owned[event] = (index, match[1])
    return original, data, owned


def dispatch(home, action, args=(), end=False):
    state = home / "claude-mem-sync"
    path = home / "hooks.json"
    original, data, owned = read_hooks(path, state)
    if action == "uninstall":
        for event, (index, _) in owned.items():
            del data["hooks"][event][index]
        if owned:
            atomic_write(path, original, data)
        print("Claude-Mem sync hooks removed. Local state and backups retained.")
        return 0

    if any(p.resolve() != p for p in (state, state / "versions", state / "venv/Scripts/python.exe")):
        raise ValueError("Refusing linked Claude-Mem sync state or versions directory.")
    if action == "install":
        digest = version(SOURCE)
    else:
        if action == "status":
            print("Registered hooks:", ", ".join(owned) or "none", "(check trust in /hooks)", flush=True)
        if "SessionStart" not in owned:
            if action == "status" and not owned:
                return 0
            raise ValueError("Install Claude-Mem sync first.")
        digest = owned["SessionStart"][1]
        if any(v != digest for _, v in owned.values()):
            raise ValueError("Inconsistent hook versions. Reinstall Claude-Mem sync.")
        if action == "status" and version(SOURCE) != digest:
            print("The checkout differs from the installed runtime. Reinstall to update.", flush=True)
    target = state / "versions" / digest
    if target.resolve() != target:
        raise ValueError("Refusing linked runtime directory.")
    if action == "install" and not target.exists():
        target.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
            stage = Path(tmp) / digest
            shutil.copytree(SOURCE, stage, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
            if version(stage) != digest:
                raise ValueError("Runtime changed while copying.")
            stage.rename(target)
    if version(target) != digest:
        raise ValueError("Installed runtime was modified. Review the version folder manually.")

    if action == "install":
        from tools.claude_mem_sync.bootstrap import ensure_venv
        ensure_venv(state)
    result = subprocess.run([*runtime(state, digest), action, *args], check=False)
    if action != "install" or result.returncode:
        return result.returncode
    changed = False
    for event in EVENTS:
        if event == "SessionEnd" and not end:
            if event in owned:
                del data["hooks"][event][owned[event][0]]
                changed = True
            continue
        groups = data["hooks"].setdefault(event, [])
        desired = hook_group(state, digest, event)
        if event not in owned:
            groups.append(desired)
            changed = True
        elif owned[event][1] != digest:
            groups[owned[event][0]] = desired
            changed = True
    if changed:
        atomic_write(path, original, data)
    print(f"{MARK} registered. Review and trust only the intended commands in /hooks.")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    modes = parser.add_subparsers(dest="action", required=True)
    install = modes.add_parser("install", allow_abbrev=False)
    install.add_argument("--share", type=Path, help="Shared folder, unconfigured by default")
    install.add_argument("--end-of-day", action="store_true",
                         help="Also register SessionEnd. If a session ends early, export later changes manually.")
    modes.add_parser("uninstall", help="Remove only the managed hooks and retain local state")
    for action in ("status", "key-init", "key-import", "approve", "revoke", "sync", "dry-run", "export", "import", "rollback"):
        modes.add_parser(action, add_help=False)
    opts, args = parser.parse_known_args()
    if opts.action in ("install", "uninstall") and args:
        parser.error("Unexpected setup arguments")
    if os.name != "nt":
        parser.error("Claude-Mem sync setup requires Windows.")
    if opts.action == "install" and opts.share:
        args = ["--share", str(opts.share)]
    try:
        return dispatch(get_home(), opts.action, args, getattr(opts, "end_of_day", False))
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as exc:
        parser.exit(1, str(exc) + "\n")


if __name__ == "__main__":
    raise SystemExit(main())
