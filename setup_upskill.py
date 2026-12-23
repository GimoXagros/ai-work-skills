"""Opt-in registration of the daily first-session Codex Upskill hook (Windows)."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parent
RUNNER = ROOT / "tools/upskill/startup.py"
PROMPT = ROOT / "tools/upskill/prompt.md"
MARK = "AIWorkSkills daily Upskill"

def get_home():
    return Path(os.environ.get("CODEX_HOME", Path.home() / ".codex")).resolve()

def existing_groups(data):
    return data.setdefault("hooks", {}).setdefault("SessionStart", [])

def is_owned(group):
    handlers = group.get("hooks", [])
    return len(handlers) == 1 and handlers[0].get("statusMessage") == MARK and "ai-work-skills-upskill" in handlers[0].get("command", "")

def merge_hook(data, desired):
    groups = existing_groups(data)
    owned = [g for g in groups if is_owned(g)]
    if len(owned) > 1:
        raise ValueError("Multiple Upskill hooks exist; review them manually.")
    if owned and owned[0] == desired:
        return False
    if owned:
        groups[groups.index(owned[0])] = desired
    else:
        groups.append(desired)
    return True

def codex_binary(home):
    digest = hashlib.sha256((ROOT / "tools/cli/package-lock.json").read_bytes()).hexdigest()[:16]
    pinned = home / "toolchains/ai-work-skills-cli" / digest / "node_modules/@openai/codex-win32-x64/vendor/x86_64-pc-windows-msvc/bin/codex.exe"
    if pinned.is_file():
        return pinned, True
    exe = shutil.which("codex.exe")
    if exe:
        return Path(exe).resolve(), False
    raise ValueError("Install the standalone Codex CLI first (setup_local_cli.py).")

def ps_quote(s):
    return "'" + str(s).replace("'", "''") + "'"

def hook_group(python, runner, repo, state, codex, pinned):
    args = [python, runner, "--repo", repo, "--state", state, "--codex", codex]
    if pinned:
        args.append("--standalone")
    # Native PowerShell command override: no command interpolation from hook inputs.
    command = "& " + " ".join(ps_quote(x) for x in args)
    return {"matcher": "^(startup|resume)$", "hooks": [{
        "type":"command", "command":command, "commandWindows":command,
        "async":True, "timeout":600, "statusMessage":MARK
    }]}

def atomic_write(path, original, data):
    if path.is_symlink() or (path.read_bytes() if path.exists() else None) != original:
        raise RuntimeError("hooks.json changed; refusing overwrite.")
    staged = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
            staged=Path(f.name)
            f.write((json.dumps(data, ensure_ascii=False, indent=2)+"\n").encode("utf-8"))
        if original is not None:
            backup = path.parent / "integration-backups" / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
            backup.mkdir(parents=True)
            (backup / "hooks.json").write_bytes(original)
        if (path.read_bytes() if path.exists() else None) != original:
            raise RuntimeError("hooks.json changed; refusing overwrite.")
        staged.replace(path)
    finally:
        if staged:
            staged.unlink(missing_ok=True)

def install(home):
    if os.name != "nt":
        raise ValueError("This Windows hook setup is not supported on this OS.")
    if not (ROOT / ".git").is_dir():
        raise ValueError("Use a stable Git checkout of ai-work-skills, not a temporary ZIP.")
    codex, pinned = codex_binary(home)
    # A distinct versioned command path means changed executable content gets a new trust review.
    files = (RUNNER, PROMPT, ROOT / "skills/improve-system/SKILL.md")
    digest = hashlib.sha256(b"\0".join(p.read_bytes() for p in files)).hexdigest()[:16]
    state = home / "ai-work-skills-upskill"
    target = state / "versions" / digest
    target.mkdir(parents=True, exist_ok=True)
    for src in files:
        dst = target / src.name
        if dst.is_symlink() or (dst.exists() and dst.read_bytes() != src.read_bytes()):
            raise ValueError("Unexpected existing hook file; review it manually.")
        if not dst.exists():
            shutil.copy2(src, dst)
    path = home / "hooks.json"
    if path.is_symlink():
        raise ValueError("Refusing linked hooks.json.")
    original = path.read_bytes() if path.exists() else None
    data = json.loads(original) if original is not None else {}
    desired = hook_group(Path(sys.executable).resolve(), target/"startup.py", ROOT, state, codex, pinned)
    if merge_hook(data, desired):
        atomic_write(path, original, data)
        print("Upskill SessionStart hook registered. Review and trust this specific hook in /hooks.")
    else:
        print("CURRENT: Upskill SessionStart hook")
    print("Do not trust/enable before disabling another recurring Upskill on this PC/account.")

def status(home):
    path = home/"hooks.json"
    if not path.is_file():
        print("NOT REGISTERED")
        return
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    print("REGISTERED" if any(is_owned(g) for g in data.get("hooks",{}).get("SessionStart",[])) else "NOT REGISTERED")
    print("Trust status must be checked in Codex /hooks.")
    runs = home/"ai-work-skills-upskill"/"runs"
    for report in sorted(runs.glob("*/status.json"), reverse=True)[:3]:
        print(report.parent.name, report.read_text(encoding="utf-8"))

def remove(home):
    path = home/"hooks.json"
    if not path.is_file():
        return
    if path.is_symlink():
        raise ValueError("Refusing linked hooks.json.")
    original = path.read_bytes()
    data = json.loads(original)
    groups = data.get("hooks",{}).get("SessionStart",[])
    remaining = [g for g in groups if not is_owned(g)]
    if remaining != groups:
        data["hooks"]["SessionStart"] = remaining
        atomic_write(path, original, data)
        print("Upskill hook removed; past local reports kept.")
    else:
        print("NOT REGISTERED")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    mode=p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--install",action="store_true")
    mode.add_argument("--status",action="store_true")
    mode.add_argument("--remove",action="store_true")
    p.add_argument("--confirm-local-only",action="store_true",help="Confirm another automatic Upskill will be disabled before trusting this hook")
    a=p.parse_args()
    if a.install and not a.confirm_local_only:
        p.error("Use --confirm-local-only after planning to disable the previous automatic Upskill.")
    try:
        if a.install: install(get_home())
        elif a.status: status(get_home())
        else: remove(get_home())
    except (ValueError, OSError, RuntimeError) as e:
        p.exit(1, str(e)+"\n")

if __name__=="__main__":
    main()
