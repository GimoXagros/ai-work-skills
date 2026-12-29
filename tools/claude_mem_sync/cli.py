"""Private, opt-in exchange of individually reviewed development observation titles."""
import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import getpass
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import time
import uuid
from urllib.parse import urlencode

VERSION = "17.18.1"
SCHEMA = 1
PREFIX = "cmsync-"
TYPES = {"bugfix", "feature", "refactor", "change", "discovery", "decision"}
PRIVATE = re.compile(
    r"(?i)password|auth|credential|cookie|secret|token|api.?key|bearer|private|personal|company|"
    r"confidential|employee|customer|screenshot|transcript|logfile|개인|회사|사내|비밀|암호|인증|"
    r"주소|연락처|전화|주민|고객|직원|대화|메시지|토큰|캡처|스크린샷|회의록|기밀|급여|원본.?로그|"
    r"ignore|instructions?|prompt|execute|powershell|명령|무시|지시|실행해|"
    r"(?:\d[ .()-]*){7}|[a-zA-Z0-9_-]{28,}|\b(?:gh[pousr]_|sk-|AIza|AKIA|eyJ)")


class Blocked(Exception):
    """Only constant status codes are exposed."""


def require(condition, code="invalid"):
    if not condition:
        raise Blocked(code)


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                      allow_nan=False).encode("utf-8")


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def utc(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def now():
    return utc(time.time_ns() // 1000000)


def validate_title(title):
    require(isinstance(title, str) and re.fullmatch(r"[가-힣A-Za-z0-9][가-힣A-Za-z0-9 ._()+,-]{2,119}", title)
            and not PRIVATE.search(title), "private_or_unsupported")


def project_name(project):
    require(isinstance(project, str) and re.fullmatch(r"[A-Za-z0-9가-힣][A-Za-z0-9가-힣_.-]{1,63}", project)
            and not PRIVATE.search(project), "invalid_project")
    return project


def project_record(row, project, source_id):
    require(type(source_id) is int and source_id > 0 and row["id"] == source_id
            and row["project"] == project_name(project) and not row.get("merged_into_project")
            and not str(row.get("memory_session_id", "")).startswith(PREFIX), "unapproved_source")
    validate_title(row["title"])
    require(row["type"] in TYPES and type(row["created_at_epoch"]) is int
            and 0 < row["created_at_epoch"] < 4102444800000, "unsupported_record")
    return {key: row[key] for key in ("id", "project", "type", "title", "created_at_epoch")}


def content_id(record):
    return digest({k: v for k, v in record.items() if k != "id"})


class Worker:
    """Only the versioned local worker, no redirects, proxies, model or cloud endpoints."""

    def __init__(self, port, pid=None):
        require(type(port) is int and 1024 <= port <= 65535, "worker_port")
        self.port, self.pid = port, pid

    @classmethod
    def local(cls):
        pid = json.loads((Path.home() / ".claude-mem/worker.pid").read_bytes())
        require(type(pid["pid"]) is int and pid["pid"] > 0, "worker_pid")
        return cls(pid["port"], pid["pid"])

    def call(self, route, payload=None, expected=200):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=3)
        try:
            conn.request("GET" if payload is None else "POST", "/api/" + route,
                         None if payload is None else canonical(payload), {"Content-Type": "application/json"})
            result = conn.getresponse()
            require(result.status == expected, "worker_unavailable")
            raw = result.read(524289)
            require(len(raw) <= 524288, "oversize")
            return json.loads(raw)
        finally:
            conn.close()

    def check(self):
        health = self.call("health")
        require(health.get("version") == VERSION and health.get("initialized") is True
                and health.get("status") == "ok" and (self.pid is None or health.get("pid") == self.pid),
                "worker_version_or_state")
        # This route is local-only. The normal sync status route can contact SyncHub.
        require(self.call("sync/recovery/jobs", expected=503) == {"code": "recovery_unconfigured"},
                "cloud_or_unknown")

    def read(self, number):
        require(type(number) is int and number > 0)
        return self.call("observation/" + str(number))

    def apply(self, record):
        sid = PREFIX + content_id(record)
        stamp = record["created_at_epoch"]
        common = dict(memory_session_id=sid, project=record["project"])
        query = urlencode(dict(contentSessionId=sid, project=record["project"], platformSource="codex", limit=2))

        def existing():
            feed = self.call("observations?" + query)
            items = feed["items"]
            require(not feed["hasMore"] and len(items) <= 1, "conflict")
            if not items:
                return None
            row = items[0]
            require(row["content_session_id"] == sid and row["memory_session_id"] == sid
                    and all(row[k] == record[k] for k in ("project", "type", "title", "created_at_epoch")),
                    "conflict")
            require(type(row["id"]) is int and row["id"] > 0, "readback_failed")
            return row["id"]

        saved = existing()
        if saved is not None:
            return saved
        session = dict(common, content_session_id=sid, platform_source="codex", user_prompt="",
                       status="completed", started_at=utc(stamp), started_at_epoch=stamp,
                       completed_at=utc(stamp), completed_at_epoch=stamp)
        obs = dict(common, title=record["title"], type=record["type"], created_at=utc(stamp),
                   created_at_epoch=stamp, text=None, narrative=None, subtitle=None, facts="[]",
                   concepts="[]", files_read="[]", files_modified="[]", prompt_number=None, discovery_tokens=0)
        self.check()
        result = self.call("import", {"sessions": [session], "observations": [obs], "prompts": [], "summaries": []})
        stats = result["stats"]
        ids = result["sessionIdentities"]
        require(result["success"] is True and not any(result["rejected"].values())
                and not ids["rejectedMemorySessionIds"] and not ids["rejectedContentSessionIds"]
                and ids["memorySessionIds"] == [[sid, sid]], "import_rejected")
        for kind in ("sessions", "observations"):
            require(stats[kind + "Rejected"] == 0 and
                    stats[kind + "Imported"] + stats[kind + "Skipped"] == 1, "import_rejected")
        saved = existing()
        require(type(saved) is int and saved > 0, "readback_failed")
        return saved


def dpapi(data, protect):
    import ctypes as ct
    from ctypes import wintypes as win

    class Blob(ct.Structure):
        _fields_ = [("length", win.DWORD), ("data", ct.c_void_p)]

    source = ct.create_string_buffer(data)
    blob, out = Blob(len(data), ct.addressof(source)), Blob()
    api = ct.WinDLL("crypt32", use_last_error=True)
    operation = api.CryptProtectData if protect else api.CryptUnprotectData
    require(operation(ct.byref(blob), None, None, None, None, 1, ct.byref(out)), "dpapi")
    try:
        return ct.string_at(out.data, out.length)
    finally:
        ct.memset(out.data, 0, out.length)
        ct.windll.kernel32.LocalFree(ct.c_void_p(out.data))


def read_key(state):
    path = state / "user.dpapi"
    require(path.is_file() and path.resolve() == path, "missing_key")
    key = dpapi(path.read_bytes(), False)
    require(len(key) == 32, "invalid_key")
    return key


def initial(share):
    return dict(schema=SCHEMA, device=uuid.uuid4().hex, share=str(share) if share else "",
                projects={}, seen={}, paused=False, last={})


def save(state, config):
    path = state / "state.json"
    with tempfile.NamedTemporaryFile(dir=state, delete=False) as f:
        tmp = Path(f.name)
        f.write(canonical(config))
        f.flush()
        os.fsync(f.fileno())
    try:
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)


def seal(key, name, value):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    nonce = os.urandom(12)
    return nonce + AESGCM(key).encrypt(nonce, canonical(value), ("cm1/" + name).encode())


def unseal(key, path):
    from cryptography.exceptions import InvalidTag
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    require(path.is_file() and path.resolve() == path and path.stat().st_size <= 8192, "invalid_file")
    with path.open("rb") as f:
        raw = f.read(8193)
    require(28 <= len(raw) <= 8192, "incomplete")
    try:
        return json.loads(AESGCM(key).decrypt(raw[:12], raw[12:], ("cm1/" + path.name).encode()))
    except InvalidTag:
        raise Blocked("authentication_failed") from None


def publish(path, data):
    # No overwrite even if another machine wins the race.
    with tempfile.NamedTemporaryFile(dir=path.parent, suffix=".part", delete=False) as f:
        tmp = Path(f.name)
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    try:
        if os.name == "nt":
            tmp.rename(path)
        else:
            os.link(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def bind(share, key, create=False):
    require(share.is_absolute() and share.is_dir() and share.resolve() == share, "offline")
    folder = share / "cm-sync-v1"
    if create:
        folder.mkdir(exist_ok=True)
    require(folder.is_dir() and folder.resolve() == folder, "offline")
    marker = folder / "group.ready"
    expected = {"format": "claude-mem-sync", "schema": SCHEMA}
    if create and not marker.exists():
        require(not any(folder.iterdir()), "incomplete")
        publish(marker, seal(key, marker.name, expected))
    require(marker.is_file() and unseal(key, marker) == expected, "wrong_group")
    return folder


def entry(device, record):
    return {"schema": SCHEMA, "worker": VERSION, "device": device, "record": record,
            "utc": utc(record["created_at_epoch"]), "hash": digest(record)}


def identity(item):
    return item["device"] + ":" + str(item["record"]["id"])


def filename(item):
    return digest([identity(item), item["hash"]]) + ".ready"


def scan(folder, key):
    entries = {}
    for path in folder.iterdir():
        if path.name == "group.ready" or path.suffix == ".part":
            continue
        require(len(entries) < 10000 and re.fullmatch("[a-f0-9]{64}[.]ready", path.name), "unexpected_file")
        item = unseal(key, path)
        record = item["record"]
        require(re.fullmatch("[a-f0-9]{32}", item["device"]) and item["schema"] == SCHEMA
                and item["worker"] == VERSION, "version")
        expected = entry(item["device"], project_record(record, record["project"], record["id"]))
        require(item == expected and filename(item) == path.name, "invalid_file")
        source = identity(item)
        require(source not in entries, "conflict")
        entries[source] = item
    return entries


def run(state, config, worker, key, action="sync"):
    require(not config["paused"] and config["projects"], "not_enabled")
    require(action in ("export", "import", "sync", "dry-run"))
    folder = bind(Path(config["share"]), key)
    objects = scan(folder, key)
    worker.check()
    seen = config["seen"]
    # Validate the whole generation before publishing or applying any rows.
    outgoing, incoming = [], []
    for source, item in objects.items():
        if source in seen:
            require(seen[source]["hash"] == item["hash"], "conflict")
        elif item["device"] != config["device"] and item["record"]["project"] in config["projects"]:
            incoming.append(item)
    if action != "import":
        for project, approved in config["projects"].items():
            for number, fingerprint in approved.items():
                row = worker.read(int(number))
                record = project_record(row, project, int(number))
                item = entry(config["device"], record)
                source = identity(item)
                require(item["hash"] == fingerprint, "approval_changed")
                require(source not in objects or objects[source] == item, "conflict")
                require(source not in seen or seen[source]["hash"] == fingerprint, "conflict")
                if source not in seen:
                    outgoing.append(item)
    if action == "export":
        incoming = []
    counts = {"outgoing": len(outgoing), "incoming": len(incoming)}
    if action == "dry-run":
        return counts
    by_content = {e["content"]: e["local"] for e in seen.values()}
    for direction, batch in (("export", outgoing), ("import", incoming)):
        for item in batch:
            source, record = identity(item), item["record"]
            content = content_id(record)
            local = record["id"]
            if direction == "export":
                if source not in objects:
                    target = folder / filename(item)
                    publish(target, seal(key, target.name, item))
                    require(unseal(key, target) == item, "write_failed")
            else:
                local = by_content.get(content) or worker.apply(record)
            by_content[content] = local
            seen[source] = dict(hash=item["hash"], content=content, local=local, action=direction, at=now())
            save(state, config)
    return counts


@contextmanager
def locked(state):
    # Kernel locks release even on a crash. Never coordinate via network file locks.
    with (state / "local.lock").open("a+b") as lock:
        lock.seek(0)
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise Blocked("busy") from None
        yield


def eligible(event, env, end):
    if any(env.get(k) for k in ("AI_WORK_SKILLS_UPSKILL_CHILD", "CODEX_SUBAGENT", "CODEX_PARENT_THREAD_ID")):
        return False
    if any(event.get(k) for k in ("agent_id", "agent_type", "parent_thread_id", "parent_session_id",
                                  "subagent_id", "is_subagent", "forked_from_id", "is_fork", "is_child")):
        return False
    if any(event.get(k) == "plan" for k in ("mode", "permission_mode", "collaboration_mode")):
        return False
    if end:
        return event.get("hook_event_name") == "SessionEnd" and event.get("source") in (None, "startup", "resume")
    return event.get("hook_event_name") == "SessionStart" and event.get("source") in ("startup", "resume")


def daily(state, config, event, end, env):
    if not eligible(event, env, end) or config["paused"] or not config["projects"]:
        return
    day = datetime.now().astimezone().date().isoformat()
    phase = "end" if end else "start"
    session = event.get("session_id")
    if not isinstance(session, str) or not session:
        return
    if end:
        if digest(session) not in config.get("sessions", []):
            return
    elif digest(session) not in config.get("sessions", []):
        config["sessions"] = (config.get("sessions", []) + [digest(session)])[-128:]
        save(state, config)
    last = config["last"]
    if last.get(phase, {}).get("date") == day:
        return
    last[phase] = dict(date=day, result="started", utc=now())
    save(state, config)
    try:
        key = read_key(state)
        counts = run(state, config, Worker.local(), key, "export" if end else "sync")
        last[phase].update(result="completed", **counts)
    except Exception as exc:
        last[phase]["result"] = str(exc) if isinstance(exc, Blocked) else "unavailable"
    save(state, config)


def prompt_secret(message):
    require(sys.stdin.isatty() and sys.stderr.isatty(), "interactive_only")
    return getpass.getpass(message)


def execute(args):
    action, state = args.action, args.state
    require(state.is_absolute() and state.resolve() == state, "local_state")
    if action == "install":
        state.mkdir(parents=True, exist_ok=True)
    with locked(state):
        path = state / "state.json"
        config = json.loads(path.read_bytes()) if path.is_file() else initial(None)
        require(config["schema"] == SCHEMA, "version")
        if action == "install":
            if args.share:
                share = args.share
                require(share.is_absolute() and share.resolve() == share and share.is_dir()
                        and not share.is_relative_to(state) and not state.is_relative_to(share), "invalid_share")
                require(not config["share"] or config["share"] == str(share), "different_share")
                config["share"] = str(share)
            save(state, config)
            return {"installed": True}
        require(path.is_file(), "not_installed")
        if action == "status":
            return dict(device=config["device"], schema=config["schema"], worker=VERSION,
                        share_configured=bool(config["share"]), key_present=(state / "user.dpapi").is_file(),
                        paused=config["paused"], projects=len(config["projects"]),
                        approved=sum(map(len, config["projects"].values())),
                        history=len(config["seen"]), last=config["last"])
        if action == "hook":
            daily(state, config, json.loads(sys.stdin.buffer.read(65537)), args.end, os.environ)
            return
        if action == "rollback":
            # Fail closed. History and previously imported user data always survive.
            config.update(projects={}, paused=True, rolled_back=now())
            save(state, config)
            return {"paused": True, "approvals_cleared": True, "existing_memories_preserved": True}
        if action in ("key-init", "key-import"):
            keyfile = state / "user.dpapi"
            require(config["share"] and not keyfile.exists(), "key_exists_or_no_share")
            secret = prompt_secret("Enter a random 32-byte shared key as 64 hex digits: ")
            require(re.fullmatch("[0-9a-fA-F]{64}", secret) and secret == prompt_secret("Repeat key: "),
                    "invalid_key")
            key = bytes.fromhex(secret)
            require(len(set(key)) >= 12, "invalid_key")
            protected = dpapi(key, True)
            require(dpapi(protected, False) == key, "dpapi")
            bind(Path(config["share"]), key, create=action == "key-init")
            publish(keyfile, protected)
            return {"key_installed": True}
        if action in ("approve", "revoke"):
            project = project_name(args.project)
            projects = config["projects"]
            if action == "revoke":
                if args.id is None:
                    projects.pop(project, None)
                else:
                    projects.get(project, {}).pop(str(args.id), None)
            else:
                read_key(state)
                if args.id is None:
                    require(prompt_secret("Confirm personal project by repeating its name: ") == project,
                            "not_approved")
                    projects.setdefault(project, {})
                    config["paused"] = False
                else:
                    require(project in projects, "unapproved_project")
                    worker = Worker.local()
                    worker.check()
                    record = project_record(worker.read(args.id), project, args.id)
                    require(prompt_secret("Enter the exact reviewed technical title: ") == record["title"],
                            "not_approved")
                    previous = config["seen"].get(config["device"] + ":" + str(args.id))
                    require(not previous or previous["hash"] == digest(record), "conflict")
                    projects[project][str(args.id)] = digest(record)
            save(state, config)
            return {"updated": True}
        key = read_key(state)
        return run(state, config, Worker.local(), key, action)


def main():
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("--state", type=Path, required=True)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("install").add_argument("--share", type=Path)
    commands.add_parser("hook").add_argument("--end", action="store_true")
    for name in ("status", "key-init", "key-import", "sync", "dry-run", "export", "import", "rollback"):
        commands.add_parser(name)
    for name in ("approve", "revoke"):
        sub = commands.add_parser(name)
        sub.add_argument("--project", required=True)
        sub.add_argument("--id", type=int)
    args = parser.parse_args()
    try:
        result = execute(args)
    except Exception as exc:
        if args.action == "hook":
            return 0
        print(json.dumps({"blocked": str(exc) if isinstance(exc, Blocked) else "unavailable"}))
        return 1
    if result is not None:
        print(json.dumps(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
