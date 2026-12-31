"""Lưu trạng thái trong SQLite."""

from __future__ import annotations

import json
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timedelta
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS products (
  channel TEXT NOT NULL, product_id TEXT NOT NULL, sku TEXT, updated_at TEXT, data TEXT NOT NULL,
  PRIMARY KEY (channel, product_id));
CREATE TABLE IF NOT EXISTS assets (
  channel TEXT NOT NULL, sha256 TEXT NOT NULL, sku TEXT, path TEXT, duration REAL, data TEXT NOT NULL,
  PRIMARY KEY (channel, sha256));
CREATE TABLE IF NOT EXISTS jobs (
  id INTEGER PRIMARY KEY, channel TEXT NOT NULL, local_day TEXT NOT NULL, slot INTEGER NOT NULL,
  product_id TEXT NOT NULL, input_hash TEXT NOT NULL, state TEXT NOT NULL,
  attempts INTEGER NOT NULL DEFAULT 0, lease_until REAL, lease_id TEXT, reason TEXT NOT NULL DEFAULT '',
  angle TEXT NOT NULL, clip_set TEXT NOT NULL, plan TEXT NOT NULL,
  UNIQUE (channel, local_day, slot));
CREATE TABLE IF NOT EXISTS outputs (
  job_id INTEGER PRIMARY KEY REFERENCES jobs(id), path TEXT NOT NULL, sha256 TEXT NOT NULL, data TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS metrics (
  channel TEXT NOT NULL, date TEXT NOT NULL, product_id TEXT NOT NULL,
  views INTEGER, clicks INTEGER, settled_commission_vnd REAL,
  PRIMARY KEY (channel, date, product_id));
CREATE TABLE IF NOT EXISTS events (
  id INTEGER PRIMARY KEY, channel TEXT NOT NULL, local_day TEXT NOT NULL, at TEXT NOT NULL,
  step TEXT NOT NULL, status TEXT NOT NULL, detail TEXT NOT NULL);
"""

DEAD = ("BLOCKED", "SKIPPED", "FAILED")


def _dump(value) -> str:
    return json.dumps(value, ensure_ascii=False)


def _job(row) -> dict | None:
    if row is None:
        return None
    job = dict(row)
    job["plan"] = json.loads(job["plan"])
    return job


class Store:
    def __init__(self, path: Path, channel: str):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.channel = channel
        self.db = sqlite3.connect(path, timeout=10, isolation_level=None)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript(SCHEMA)

    def close(self):
        self.db.close()

    @contextmanager
    def tx(self):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            yield self.db
        except BaseException:
            self.db.execute("ROLLBACK")
            raise
        self.db.execute("COMMIT")

    # products / assets
    def replace_products(self, records: list[dict]):
        with self.tx() as db:
            db.execute("DELETE FROM products WHERE channel=?", (self.channel,))
            db.executemany(
                "INSERT INTO products VALUES (?,?,?,?,?)",
                [(self.channel, r["product_id"], str(r.get("sku")), r.get("updated_at"), _dump(r)) for r in records],
            )

    def products(self) -> list[dict]:
        rows = self.db.execute("SELECT data FROM products WHERE channel=? ORDER BY product_id", (self.channel,))
        return [json.loads(r["data"]) for r in rows]

    def product(self, product_id: str) -> dict | None:
        row = self.db.execute("SELECT data FROM products WHERE channel=? AND product_id=?", (self.channel, product_id)).fetchone()
        return json.loads(row["data"]) if row else None

    def save_asset(self, entry: dict, duration: float):
        self.db.execute(
            "INSERT OR REPLACE INTO assets VALUES (?,?,?,?,?,?)",
            (self.channel, entry["sha256"], entry["sku"], entry["path"], duration, _dump(entry)),
        )

    def asset_duration(self, sha: str) -> float | None:
        row = self.db.execute("SELECT duration FROM assets WHERE channel=? AND sha256=?", (self.channel, sha)).fetchone()
        return row["duration"] if row else None

    # jobs
    def add_job(self, day, slot, product_id, input_hash, plan) -> bool:
        cur = self.db.execute(
            "INSERT OR IGNORE INTO jobs (channel, local_day, slot, product_id, input_hash, state, angle, clip_set, plan)"
            " VALUES (?,?,?,?,?,'PLANNED',?,?,?)",
            (self.channel, day, slot, product_id, input_hash, plan["angle"], plan["clip_set"], _dump(plan)),
        )
        return cur.rowcount == 1

    def job(self, job_id: int) -> dict | None:
        return _job(self.db.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone())

    def jobs(self, day: str | None = None) -> list[dict]:
        if day is None:
            rows = self.db.execute("SELECT * FROM jobs WHERE channel=? ORDER BY local_day, slot", (self.channel,))
        else:
            rows = self.db.execute("SELECT * FROM jobs WHERE channel=? AND local_day=? ORDER BY slot", (self.channel, day))
        return [_job(r) for r in rows]

    def used(self) -> tuple[set, set, set]:
        """Chủ đề, bộ clip và từng clip đã dùng. Job bị chặn trước khi render được trả lại."""
        topics, sets, clips = set(), set(), set()
        for job in self.jobs():
            if job["state"] in DEAD and not self.output(job["id"]):
                continue
            topics.add((job["product_id"], job["angle"]))
            sets.add(job["clip_set"])
            clips.update(scene["sha256"] for scene in job["plan"]["scenes"])
        return topics, sets, clips

    def move(self, job_id: int, old: str, new: str, reason: str = "", plan: dict | None = None) -> bool:
        cur = self.db.execute(
            "UPDATE jobs SET state=?, reason=?, plan=COALESCE(?, plan), lease_until=NULL, lease_id=NULL"
            " WHERE id=? AND state=?",
            (new, reason, _dump(plan) if plan is not None else None, job_id, old),
        )
        return cur.rowcount == 1

    def set_plan(self, job_id: int, plan: dict):
        self.db.execute("UPDATE jobs SET plan=? WHERE id=?", (_dump(plan), job_id))

    def claim(self, job_id: int, now: datetime, lease_minutes: float, max_attempts: int) -> str | None:
        """Nhận job để render. Chỉ một tiến trình nhận được."""
        token = uuid.uuid4().hex
        until = (now + timedelta(minutes=lease_minutes)).timestamp()
        with self.tx() as db:
            cur = db.execute(
                "UPDATE jobs SET state='RENDERING', attempts=attempts+1, lease_until=?, lease_id=?, reason=''"
                " WHERE id=? AND state='SCRIPTED' AND attempts<?",
                (until, token, job_id, max_attempts),
            )
            return token if cur.rowcount == 1 else None

    def finish(self, job_id: int, token: str, state: str, reason: str = "", refund: bool = False) -> bool:
        cur = self.db.execute(
            "UPDATE jobs SET state=?, reason=?, attempts=attempts-?, lease_until=NULL, lease_id=NULL"
            " WHERE id=? AND state='RENDERING' AND lease_id=?",
            (state, reason, 1 if refund else 0, job_id, token),
        )
        return cur.rowcount == 1

    def expired(self, now: datetime) -> list[dict]:
        rows = self.db.execute(
            "SELECT * FROM jobs WHERE channel=? AND state='RENDERING' AND lease_until<=?", (self.channel, now.timestamp())
        )
        return [_job(r) for r in rows]

    # outputs
    def save_output(self, job_id: int, path: str, sha: str, data: dict):
        self.db.execute("INSERT OR REPLACE INTO outputs VALUES (?,?,?,?)", (job_id, path, sha, _dump(data)))

    def output(self, job_id: int) -> dict | None:
        row = self.db.execute("SELECT * FROM outputs WHERE job_id=?", (job_id,)).fetchone()
        return {**dict(row), "data": json.loads(row["data"])} if row else None

    # metrics
    def save_metrics(self, rows: list[tuple]):
        with self.tx() as db:
            db.executemany("INSERT OR REPLACE INTO metrics VALUES (?,?,?,?,?,?)", [(self.channel, *r) for r in rows])

    def metrics(self) -> list[dict]:
        return [dict(r) for r in self.db.execute("SELECT * FROM metrics WHERE channel=? ORDER BY date", (self.channel,))]

    # events
    def event(self, day: str, now: datetime, step: str, status: str, detail):
        self.db.execute(
            "INSERT INTO events (channel, local_day, at, step, status, detail) VALUES (?,?,?,?,?,?)",
            (self.channel, day, now.isoformat(timespec="seconds"), step, status, _dump(detail)),
        )

    def events(self, day: str) -> list[dict]:
        rows = self.db.execute("SELECT * FROM events WHERE channel=? AND local_day=? ORDER BY id", (self.channel, day))
        return [{**dict(r), "detail": json.loads(r["detail"])} for r in rows]
