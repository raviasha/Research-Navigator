"""M1 · Immutable project snapshots. Only compare-and-append changes the visible head."""

import json
import sqlite3
import zlib
from contextlib import closing, contextmanager
from datetime import UTC, datetime


def now():
    return datetime.now(UTC).isoformat(timespec="milliseconds")


class Conflict(Exception):
    pass


class Store:
    def __init__(self, home):
        self.home = home
        home.mkdir(parents=True, exist_ok=True)
        self.db = home / "navigator.sqlite3"
        with closing(sqlite3.connect(self.db)) as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.executescript("""
            CREATE TABLE IF NOT EXISTS members(project TEXT, actor TEXT, role TEXT, PRIMARY KEY(project,actor));
            CREATE TABLE IF NOT EXISTS versions(project TEXT, revision INTEGER, actor TEXT, at TEXT,
               reason TEXT, name TEXT, value BLOB NOT NULL, PRIMARY KEY(project,revision));
            """)

    @contextmanager
    def connection(self, write=False):
        with closing(sqlite3.connect(self.db, timeout=10)) as db, db:
            db.row_factory = sqlite3.Row
            if write:
                db.execute("BEGIN IMMEDIATE")
            yield db

    @staticmethod
    def check(db, pid, actor):
        row = db.execute(
            "SELECT role FROM members WHERE project=? AND actor=?", (pid, actor)
        ).fetchone()
        if not row:
            raise PermissionError("Project access denied")
        return row[0]

    def load(self, pid, actor, revision=None):
        with self.connection() as db:
            self.check(db, pid, actor)
            row = db.execute(
                "SELECT value FROM versions WHERE project=? AND (? IS NULL OR revision=?) ORDER BY revision DESC LIMIT 1",
                (pid, revision, revision),
            ).fetchone()
            if not row:
                raise ValueError("Unknown project revision")
            return json.loads(zlib.decompress(row[0]))

    def context(self, pid, actor):
        with self.connection() as db:
            return {
                "actor": actor,
                "role": self.check(db, pid, actor),
                "history": [
                    dict(x)
                    for x in db.execute(
                        "SELECT revision,actor,at,reason FROM versions WHERE project=? ORDER BY revision DESC",
                        (pid,),
                    )
                ],
                "projects": [
                    dict(x)
                    for x in db.execute(
                        """SELECT v.project id,v.name FROM versions v JOIN members m ON m.project=v.project
                WHERE m.actor=? AND v.revision=1 ORDER BY v.rowid""",
                        (actor,),
                    )
                ],
            }

    def save(self, s, actor, reason, create=False):
        pid = s["id"]
        with self.connection(True) as db:
            if create:
                for user, role in (("Alex", "author"), ("Sam", "reviewer")):
                    db.execute("INSERT INTO members VALUES(?,?,?)", (pid, user, role))
            self.check(db, pid, actor)
            rev = db.execute(
                "SELECT COALESCE(MAX(revision),0) FROM versions WHERE project=?", (pid,)
            ).fetchone()[0]
            if rev != s["revision"]:
                raise Conflict
            s["revision"] += 1
            raw = json.dumps(s, allow_nan=False, ensure_ascii=False).encode()
            db.execute(
                "INSERT INTO versions VALUES(?,?,?,?,?,?,?)",
                (pid, rev + 1, actor, now(), str(reason)[:500], s["name"], zlib.compress(raw, 1)),
            )
        return s
