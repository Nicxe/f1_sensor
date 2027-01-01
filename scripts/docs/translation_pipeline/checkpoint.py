"""Private, per-checkout translation checkpoints. Only completed output is exported."""

from __future__ import annotations

from contextlib import closing, contextmanager
import fcntl
import hashlib
import json
from pathlib import Path
import sqlite3

from .provider import ProviderResult, build_request, invalid_target


def fingerprint(value) -> str:
    data = json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(data.encode()).hexdigest()


def keys_for(units, locale, glossary, model, language):
    # Include the prompt and schema as well as file context and protected spans.
    contract = fingerprint(build_request([], locale, glossary, model, language))
    return {unit["id"]: fingerprint([contract, unit]) for unit in units}


def _read(db, units, keys):
    rows = {}
    for unit in units:
        entry = db.execute(
            "SELECT target FROM segments WHERE key = ?", (keys[unit["id"]],)
        ).fetchone()
        if entry and not invalid_target(unit, entry[0]):
            rows[unit["id"]] = entry[0]
    return rows


def preview(path: Path, units: list, keys: dict) -> dict:
    if not path.is_file():
        return {}
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        return _read(db, units, keys)


@contextmanager
def checkpoint(path: Path, units: list, keys: dict):
    """Serialize paid runs per locale. The OS releases the lock even after a crash."""
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with path.with_suffix(".lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise ValueError(f"Another translation is running for {path.stem}") from exc
        with closing(sqlite3.connect(path)) as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS segments (
                    key TEXT PRIMARY KEY, target TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS attempts (
                    id INTEGER PRIMARY KEY, plan TEXT NOT NULL,
                    started TEXT DEFAULT CURRENT_TIMESTAMP,
                    status TEXT DEFAULT 'interrupted', response_id TEXT,
                    input_tokens INTEGER, cached_tokens INTEGER, output_tokens INTEGER,
                    usd REAL, rejected TEXT
                );
                CREATE INDEX IF NOT EXISTS by_plan ON attempts(plan);
            """)
            yield Checkpoint(db, units, keys)


class Checkpoint:
    def __init__(self, db, units, keys):
        self.db = db
        self.keys = keys
        self.plan = fingerprint(keys)
        self.targets = _read(db, units, keys)
        self.reused = len(self.targets)
        self.start = db.execute("SELECT coalesce(max(id), 0) FROM attempts").fetchone()[
            0
        ]

    def begin(self):
        # If interrupted in flight the cost remains unknown, never recorded as free.
        with self.db:
            return self.db.execute(
                "INSERT INTO attempts(plan) VALUES (?)", (self.plan,)
            ).lastrowid

    def failure(self, attempt: int, reason: str):
        with self.db:
            self.db.execute(
                "UPDATE attempts SET status=? WHERE id=?", (reason, attempt)
            )

    def save(self, attempt: int, reply: ProviderResult):
        valid = {row["id"]: row["target"] for row in reply.translations}
        with self.db:
            self.db.executemany(
                "INSERT OR REPLACE INTO segments VALUES (?, ?)",
                [(self.keys[key], target) for key, target in valid.items()],
            )
            self.db.execute(
                """
                UPDATE attempts SET status=?, response_id=?, input_tokens=?,
                    cached_tokens=?, output_tokens=?, usd=?, rejected=? WHERE id=?
                """,
                (
                    "partial" if reply.rejected else "complete",
                    reply.response_id,
                    reply.input_tokens if reply.usage_reported else None,
                    reply.cached_tokens if reply.usage_reported else None,
                    reply.output_tokens if reply.usage_reported else None,
                    reply.estimated_cost_usd,
                    json.dumps(reply.rejected),
                    attempt,
                ),
            )
        self.targets.update(valid)

    def invalidate(self, ids):
        with self.db:
            self.db.executemany(
                "DELETE FROM segments WHERE key=?", [(self.keys[key],) for key in ids]
            )
        for key in ids:
            self.targets.pop(key, None)

    def usage(self, *, cumulative=False):
        calls, unknown, inputs, cached, outputs, usd, unpriced = self.db.execute(
            """
            SELECT count(*), count(*) - count(input_tokens), sum(input_tokens),
                sum(cached_tokens), sum(output_tokens), sum(usd), count(input_tokens) - count(usd)
            FROM attempts WHERE plan=? AND id>?
            """,
            (self.plan, 0 if cumulative else self.start),
        ).fetchone()
        return {
            "batches": calls,
            "unknown_usage": unknown,
            "input_tokens": inputs or 0,
            "cached_input_tokens": cached or 0,
            "output_tokens": outputs or 0,
            "known_usd": round(usd or 0.0, 9),
            "estimated_usd": None if unknown or unpriced else round(usd or 0.0, 9),
        }
