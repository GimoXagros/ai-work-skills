"""Run one bounded Upskill review per local calendar day, on trusted SessionStart."""
import argparse
from datetime import datetime
import json
import os
from pathlib import Path
import subprocess
import sys

CHILD_MARKER = "AI_WORK_SKILLS_UPSKILL_CHILD"

def claim(state, day):
    directory = state/"runs"/day
    directory.parent.mkdir(parents=True, exist_ok=True)
    try:
        directory.mkdir()
    except FileExistsError:
        return None
    return directory

def set_status(run, status, code=None):
    data = {"status":status, "time":datetime.now().astimezone().isoformat()}
    if code is not None:
        data["exit_code"] = code
    tmp=run/"status.tmp"
    tmp.write_text(json.dumps(data),encoding="utf-8")
    tmp.replace(run/"status.json")

def should_run(event, environ):
    return (not environ.get(CHILD_MARKER) and
            event.get("hook_event_name")=="SessionStart" and
            event.get("source") in ("startup","resume") and event.get("permission_mode")!="plan")

def run_review(args, event, environ):
    if not should_run(event, environ):
        return "SKIPPED"
    if not (args.repo/".git").is_dir() or not args.codex.is_file():
        return "BLOCKED: local repository or Codex CLI missing"
    day=datetime.now().astimezone().date().isoformat()
    run=claim(args.state,day)
    if run is None:
        return "CURRENT: first-session review already attempted today"
    set_status(run,"started")
    env=dict(environ)
    env[CHILD_MARKER]="1"
    if args.standalone:
        for key in ("CODEX_WINDOWS_REGISTERED_CORE","CODEX_WINDOWS_SANDBOX_PACKAGE_FAMILY",
                    "CODEX_APP_RUNTIME_CLI_PATH","CODEX_APP_TOOLS_PIPE_PATH","CODEX_INTERNAL_ORIGINATOR_OVERRIDE"):
            env.pop(key,None)
    # Read-only review by default: there is no interactive approval channel in a startup hook.
    # Only the final sanitized report is written by Codex; raw stdout/stderr is not retained.
    prompt=(Path(__file__).with_name("prompt.md")).read_text(encoding="utf-8")
    command=[str(args.codex)]
    if args.standalone:
        command.append("--no-daemon")
    command += ["--ask-for-approval","never","exec","--sandbox","read-only","--ephemeral",
                "--output-last-message",str(run/"report.md"),"-"]
    try:
        result=subprocess.run(command, cwd=args.repo, env=env, input=prompt,
                              encoding="utf-8", stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                              timeout=540, check=False)
        report=run/"report.md"
        ok=result.returncode==0 and report.is_file() and report.stat().st_size>0
        set_status(run,"complete" if ok else "failed",result.returncode)
        return "Upskill report ready (review only)" if ok else "Upskill attempted but failed; check local status"
    except (OSError,subprocess.TimeoutExpired):
        set_status(run,"failed")
        return "Upskill review unavailable or timed out; no automatic retry today"

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--repo",type=Path,required=True)
    p.add_argument("--state",type=Path,required=True)
    p.add_argument("--codex",type=Path,required=True)
    p.add_argument("--standalone",action="store_true")
    a=p.parse_args()
    try:
        event=json.load(sys.stdin)
        msg=run_review(a,event,os.environ)
        # Only status, never historical messages or report content, enters parent hook context.
        if not msg.startswith(("CURRENT","SKIPPED")):
            print(json.dumps({"systemMessage":msg},ensure_ascii=False))
    except (OSError,ValueError,TypeError,AttributeError):
        print(json.dumps({"systemMessage":"Upskill startup hook could not run; check local configuration."}))

if __name__=="__main__":
    main()
