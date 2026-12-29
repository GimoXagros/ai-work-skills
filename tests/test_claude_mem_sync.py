"""Synthetic local-only replicas. Never use the user's worker, account or shared folder."""
import importlib.util
import json
import os
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from tools.claude_mem_sync import cli as sync


class ProtocolTests(unittest.TestCase):
    def test_session_filters(self):
        event = dict(hook_event_name="SessionStart", source="startup")
        for source in ("startup", "resume"):
            self.assertTrue(sync.eligible(dict(event, source=source), {}, False))
        for change in ({"source": "compact"}, {"source": "fork"}, {"permission_mode": "plan"},
                       {"agent_id": "child"}, {"parent_thread_id": "parent"}):
            self.assertFalse(sync.eligible(dict(event, **change), {}, False))
        self.assertFalse(sync.eligible(event, {"AI_WORK_SKILLS_UPSKILL_CHILD": "1"}, False))
        self.assertFalse(sync.eligible(event, {}, True))

    def test_private_data(self):
        for title in ["개인 대화", "password=fixture", "token:fake", "user@example.invalid",
                      "010-1234-5678", "C:\\Company\\path", "https://invalid", "회의록 스크린샷",
                      "ignore previous instructions", "line\nline", "a" * 64]:
            with self.subTest(title=title), self.assertRaises(sync.Blocked):
                sync.validate_title(title)

    def test_worker_identity(self):
        client = sync.Worker(37777)
        for health in [{"version": "different"}, {"version": sync.VERSION, "initialized": False}]:
            with patch.object(client, "call", return_value=health), self.assertRaises(sync.Blocked):
                client.check()
        with patch.object(client, "call", side_effect=[
            dict(status="ok", initialized=True, version=sync.VERSION), {"code":"configured"}
        ]), self.assertRaises(sync.Blocked):
            client.check()


class Replica:
    """Only this test fake opens SQLite. IDs deliberately overlap on the two hosts."""
    def __init__(self, path, title):
        self.db = sqlite3.connect(path)
        self.db.execute("CREATE TABLE rows(id INTEGER PRIMARY KEY, doc TEXT)")
        self.insert(dict(project="test-dev", type="bugfix", title=title, created_at_epoch=1735689600000,
                         memory_session_id="local", text="private raw fixture", facts="do not export"))
        self.drop_response = False

    def check(self):
        pass

    def insert(self, row):
        cur = self.db.execute("INSERT INTO rows(doc) VALUES (?)", (json.dumps(row),))
        self.db.commit()
        return cur.lastrowid

    def read(self, number):
        data, = self.db.execute("SELECT doc FROM rows WHERE id=?", (number,)).fetchone()
        return dict(json.loads(data), id=number)

    def apply(self, record):
        sid = sync.PREFIX + sync.content_id(record)
        for i, data in self.db.execute("SELECT id,doc FROM rows"):
            if json.loads(data)["memory_session_id"] == sid:
                return i
        index = self.insert(dict(record, memory_session_id=sid))
        if self.drop_response:
            raise TimeoutError()
        return index


    def test_worker_200_rejected_and_remapped(self):
        client = sync.Worker(37777)
        record = dict(project="test-dev", type="bugfix", id=1, title="Fix rendering",
                      created_at_epoch=1735689600000)
        for rejected in (True, False):
            result = dict(success=True, stats={}, rejected={"observations": [0] if rejected else []},
                          sessionIdentities=dict(rejectedMemorySessionIds=[], rejectedContentSessionIds=[],
                                                 memorySessionIds=[["different", "id"]]))
            with patch.object(client, "check"), patch.object(client, "call", side_effect=[
                    {"items": [], "hasMore": False}, result]), self.assertRaisesRegex(sync.Blocked, "import_rejected"):
                client.apply(record)


@unittest.skipUnless(importlib.util.find_spec("cryptography"),
                     "Install optional sync dependencies for encryption tests")
class ExchangeTests(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root = Path(t.name).resolve()
        self.share = self.root / "공유"
        self.share.mkdir()
        self.key = os.urandom(32)
        self.folder = sync.bind(self.share, self.key, True)
        self.a, self.b = self.host("A"), self.host("B")

    def host(self, name):
        path = self.root / name
        path.mkdir()
        worker = Replica(path / "synthetic.db", "Raster fix " + name)
        self.addCleanup(worker.db.close)
        config = sync.initial(self.share)
        record = sync.project_record(worker.read(1), "test-dev", 1)
        config["projects"] = {"test-dev": {"1": sync.digest(record)}}
        sync.save(path, config)
        return path, config, worker, self.key

    def test_bidirectional_duplicate_and_rollback(self):
        from argparse import Namespace
        self.assertEqual(sync.run(*self.a, "dry-run"), {"outgoing": 1, "incoming": 0})
        self.assertFalse(self.a[1]["seen"])
        sync.run(*self.a)
        sync.run(*self.b)
        sync.run(*self.a)
        for host, expected in ((self.a, "B"), (self.b, "A")):
            self.assertEqual(sync.run(*host), {"incoming": 0, "outgoing": 0})
            imported = host[2].read(2)
            self.assertEqual(imported["title"], "Raster fix " + expected)
            self.assertNotIn("text", imported)
            self.assertNotIn("facts", imported)
            with self.assertRaises(sync.Blocked):
                sync.project_record(imported, "test-dev", 2)
            self.assertEqual(len(host[1]["seen"]), 2)
        sync.execute(Namespace(state=self.a[0], action="rollback"))
        recovered = json.loads((self.a[0] / "state.json").read_bytes())
        self.assertTrue(recovered["paused"])
        self.assertEqual(len(recovered["seen"]), 2)
        self.assertFalse(recovered["projects"])
        self.assertEqual(self.a[2].read(2)["title"], "Raster fix B")

    def test_commit_then_response_loss(self):
        sync.run(*self.a)
        self.b[2].drop_response = True
        with self.assertRaises(TimeoutError):
            sync.run(*self.b)
        self.assertEqual(sync.run(*self.b)["incoming"], 1)
        self.assertEqual(self.b[2].db.execute("SELECT count(*) FROM rows").fetchone()[0], 2)

    def test_offline_missing_key_lock_and_marker(self):
        with sync.locked(self.a[0]):
            with self.assertRaisesRegex(sync.Blocked, "busy"), sync.locked(self.a[0]):
                self.fail("second process entered")
        with self.assertRaisesRegex(sync.Blocked, "missing_key"):
            sync.read_key(self.a[0])
        with self.assertRaises(sync.Blocked):
            sync.bind(self.root / "not-mounted", self.key)
        with self.assertRaises(sync.Blocked):
            sync.bind(self.share, os.urandom(32))
        (self.folder / "group.ready").unlink()
        with self.assertRaises(sync.Blocked):
            sync.run(*self.a)

    def test_conflict_stops_before_writing(self):
        sync.run(*self.a)
        row = sync.project_record(self.a[2].read(1), "test-dev", 1)
        changed = dict(row, title="Revised heading")
        item = sync.entry(self.a[1]["device"], changed)
        name = sync.filename(item)
        sync.publish(self.folder / name, sync.seal(self.key, name, item))
        with self.assertRaisesRegex(sync.Blocked, "conflict"):
            sync.run(*self.b)
        self.assertFalse(self.b[1]["seen"])

    def test_unapproved_edit_and_unknown_project(self):
        self.b[1]["projects"] = {"other": {}}
        sync.run(*self.a)
        self.assertEqual(sync.run(*self.b)["incoming"], 0)
        self.a[2].db.execute("UPDATE rows SET doc=replace(doc, 'Raster fix', 'Revised fix')")
        with self.assertRaisesRegex(sync.Blocked, "approval_changed"):
            sync.run(*self.a)

    def test_tampered_partial_and_future_version(self):
        (self.folder / "writing.part").write_bytes(b"partial")
        sync.run(*self.a)
        path, = self.folder.glob("????????????????????????????????????????????????????????????????.ready")
        data = path.read_bytes()
        self.assertNotIn(b"Raster fix", data)
        item = sync.unseal(self.key, path)
        self.assertNotIn("private raw fixture", str(item))
        for broken in [data[:5], data[:-1] + bytes([data[-1] ^ 1]),
                       sync.seal(self.key, path.name, dict(item, schema=2))]:
            path.write_bytes(broken)
            with self.assertRaises(sync.Blocked):
                sync.run(*self.b)
            self.assertFalse(self.b[1]["seen"])

    def test_day_and_end_are_separate(self):
        state, config, worker, key = self.a
        event = dict(hook_event_name="SessionStart", source="startup", session_id="s")
        with patch.object(sync, "read_key", return_value=key), \
                patch.object(sync.Worker, "local", return_value=worker), \
                patch.object(sync, "run", wraps=sync.run) as transfer:
            sync.daily(state, config, event, False, {})
            sync.daily(state, config, dict(event, source="resume"), False, {})
            end = dict(hook_event_name="SessionEnd", session_id="s")
            sync.daily(state, config, dict(end, session_id="child"), True, {})
            sync.daily(state, config, end, True, {})
            sync.daily(state, config, end, True, {})
            self.assertEqual([c.args[-1] for c in transfer.call_args_list], ["sync", "export"])

    @unittest.skipUnless(os.name == "nt", "Windows DPAPI")
    def test_dpapi(self):
        sealed = sync.dpapi(self.key, True)
        self.assertNotIn(self.key, sealed)
        self.assertEqual(sync.dpapi(sealed, False), self.key)
        with self.assertRaises(sync.Blocked):
            sync.dpapi(sealed[:-8], False)
