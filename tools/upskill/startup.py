"""Run one bounded Upskill review per local calendar day, on trusted SessionStart."""
import argparse
from datetime import datetime
import json
import os
from pathlib import Path
import re
import sqlite3
from collections import Counter
from contextlib import closing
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

def evidence(repo, home):
    # Export only managed skill names and counters, never log lines or conversation text.
    entries = json.loads((repo/"skills-lock.json").read_text(encoding="utf-8"))["skills"]
    names = {x["name"] for x in entries}
    if not names or not all(re.fullmatch(r"[a-z0-9-]+", n) for n in names):
        raise ValueError("Invalid skill inventory")
    skills = home/"skills"
    counts = Counter()
    matched = []
    for folder in skills.iterdir():
        doc = folder/"SKILL.md"
        if folder.name.startswith(".") or folder.is_symlink() or doc.is_symlink() or not doc.is_file():
            continue
        with doc.open(encoding="utf-8-sig",errors="replace") as f:
            header = f.read(4096).split("\n---",1)[0]
        match = re.search(r"""(?m)^name:[ \t]*["']?([a-z0-9-]+)["']?[ \t]*$""",header)
        name = match[1] if match else None
        if name in names:
            counts[name] += 1
        if folder.name in names and name == folder.name:
            matched.append(name)
    data = {"managed":len(names),"matched":len(matched),"missing_or_mismatch":sorted(names-set(matched)),
            "duplicate_names":{n:c for n,c in counts.items() if c>1}}
    try:
        with closing(sqlite3.connect((home/"logs_2.sqlite").as_uri()+"?mode=ro",uri=True,timeout=2)) as db:
            rows = db.execute("""SELECT CASE WHEN feedback_log_body LIKE '%plugin="ponytail"%' THEN 'ponytail'
                WHEN feedback_log_body LIKE '%plugin="ecc"%' THEN 'ecc' ELSE 'other' END,
                count(*),sum(feedback_log_body LIKE '%failed=true%'),count(distinct thread_id)
                FROM logs WHERE target='codex_hook_timing' AND ts BETWEEN unixepoch()-86400 AND unixepoch()
                GROUP BY 1""")
            data["hook_timing_24h"] = {k:dict(events=n,failed=f,threads=t) for k,n,f,t in rows}
    except sqlite3.Error:
        data["hook_timing_24h"] = None
    return data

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
    try:
        base = Path(__file__).parent
        guide = base/"SKILL.md"
        if not guide.exists() and base.name == "upskill" and base.parent.name == "tools":
            guide = base.parents[1]/"skills/improve-system/SKILL.md"
        data = evidence(args.repo,args.state.parent)
        label = f"설치 일치 {data['matched']}/{data['managed']}"
        prompt = ((base/"prompt.md").read_text(encoding="utf-8") +
                  "\nReview guide:\n" + guide.read_text(encoding="utf-8") +
                  "\nLocal evidence:\n" + json.dumps(data) +
                  "\nInclude this exact count in the report: " + label)
        (run/"evidence.json").write_text(json.dumps(data,indent=2),encoding="utf-8")
    except (OSError, ValueError, KeyError, TypeError):
        set_status(run,"input_failed")
        return "Upskill could not load the guide or inventory"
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
        body = report.read_text(encoding="utf-8") if report.is_file() else ""
        ok = (result.returncode == 0 and label in body and
              all(name in body for name in data["duplicate_names"]))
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
