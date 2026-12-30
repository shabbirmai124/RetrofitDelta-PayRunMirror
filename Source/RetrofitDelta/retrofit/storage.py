import json
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

from .model import ROOT


class Store:
    def __init__(self, location=None):
        self.location = str(
            location or os.getenv("DATABASE_URL") or ROOT / "data" / "workspace.sqlite"
        )
        self.pg = self.location.startswith(("postgres://", "postgresql://"))

    @contextmanager
    def transaction(self):
        if self.pg:
            import psycopg

            db = psycopg.connect(self.location)
        else:
            Path(self.location).parent.mkdir(exist_ok=True, parents=True)
            db = sqlite3.connect(self.location, timeout=10)
            db.execute("PRAGMA foreign_keys=ON")
        try:
            with db:

                def run(sql, *args):
                    return db.execute(sql.replace("?", "%s") if self.pg else sql, args)

                yield run
        finally:
            db.close()

    def init(self, examples):
        with self.transaction() as run:
            run(
                "CREATE TABLE IF NOT EXISTS sites (id TEXT PRIMARY KEY,demo INTEGER NOT NULL,rev INTEGER NOT NULL,doc TEXT NOT NULL)"
            )
            run(
                "CREATE TABLE IF NOT EXISTS revisions (id TEXT REFERENCES sites(id) ON DELETE CASCADE,rev INTEGER,doc TEXT NOT NULL,PRIMARY KEY(id,rev))"
            )
            run(
                "CREATE TABLE IF NOT EXISTS observations (id TEXT PRIMARY KEY,site TEXT REFERENCES sites(id) ON DELETE CASCADE,doc TEXT NOT NULL)"
            )
            for item in examples:
                run(
                    "INSERT INTO sites VALUES (?,1,1,?) ON CONFLICT(id) DO NOTHING",
                    item["id"],
                    json.dumps(item),
                )

    def all(self, demo):
        with self.transaction() as run:
            items = {
                key: dict(json.loads(doc), notes=[])
                for key, doc in run(
                    "SELECT id,doc FROM sites WHERE demo=? ORDER BY id", int(demo)
                ).fetchall()
            }
            for key, doc in run(
                "SELECT site,observations.doc FROM observations JOIN sites ON observations.site=sites.id WHERE sites.demo=? ORDER BY observations.id DESC",
                int(demo),
            ).fetchall():
                items[key]["notes"].append(json.loads(doc))
        return list(items.values())

    def get(self, key, rev=None):
        with self.transaction() as run:
            row = run("SELECT doc,rev FROM sites WHERE id=?", key).fetchone()
            if row and rev is not None and row[1] != rev:
                row = run(
                    "SELECT doc,rev FROM revisions WHERE id=? AND rev=?", key, rev
                ).fetchone()
            if not row:
                raise KeyError
            return json.loads(row[0])

    def create(self, item):
        with self.transaction() as run:
            run("INSERT INTO sites VALUES (?,0,1,?)", item["id"], json.dumps(item))

    def replace(self, item):
        key = item["id"]
        rev = item["rev"] - 1
        with self.transaction() as run:
            old = run(
                "SELECT doc FROM sites WHERE id=? AND rev=? AND demo=0", key, rev
            ).fetchone()
            if (
                not old
                or run(
                    "UPDATE sites SET doc=?,rev=rev+1 WHERE id=? AND rev=? AND demo=0",
                    json.dumps(item),
                    key,
                    rev,
                ).rowcount
                != 1
            ):
                return False
            run("INSERT INTO revisions VALUES(?,?,?)", key, rev, old[0])
            return True

    def delete(self, key, rev):
        with self.transaction() as run:
            return (
                run(
                    "DELETE FROM sites WHERE id=? AND rev=? AND demo=0", key, rev
                ).rowcount
                == 1
            )

    def note(self, key, doc):
        with self.transaction() as run:
            if not run("SELECT id FROM sites WHERE id=?", key).fetchone():
                raise KeyError
            run(
                "INSERT INTO observations VALUES(?,?,?)",
                doc["id"],
                key,
                json.dumps(doc),
            )
