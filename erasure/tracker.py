"""Local request tracker stored in SQLite (``~/.erasure/requests.db`` by default).

Nothing leaves your machine. Set ``ERASURE_HOME`` to use a different folder.
"""

from __future__ import annotations

import os
import sqlite3
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from .deadlines import response_deadline

STATUSES = ("sent", "acknowledged", "extended", "completed", "refused", "escalated")

SCHEMA = """
CREATE TABLE IF NOT EXISTS requests (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    company_id   TEXT NOT NULL,
    company_name TEXT NOT NULL,
    request_type TEXT NOT NULL CHECK (request_type IN ('erasure', 'access')),
    sent_on      TEXT NOT NULL,
    status       TEXT NOT NULL DEFAULT 'sent',
    notes        TEXT NOT NULL DEFAULT ''
);
"""


@dataclass
class TrackedRequest:
    id: int
    company_id: str
    company_name: str
    request_type: str
    sent_on: date
    status: str
    notes: str

    @property
    def deadline(self) -> date:
        return response_deadline(self.sent_on, extended=self.status == "extended")

    @property
    def is_open(self) -> bool:
        return self.status in ("sent", "acknowledged", "extended")


def default_db_path() -> Path:
    home = Path(os.environ.get("ERASURE_HOME", Path.home() / ".erasure"))
    home.mkdir(parents=True, exist_ok=True)
    return home / "requests.db"


class Tracker:
    def __init__(self, db_path: Path | str | None = None):
        self.db_path = Path(db_path) if db_path else default_db_path()
        self.conn = sqlite3.connect(self.db_path)
        self.conn.execute(SCHEMA)
        self.conn.commit()

    def close(self) -> None:
        self.conn.close()

    def __enter__(self) -> Tracker:
        return self

    def __exit__(self, *exc) -> None:
        self.close()

    def add(
        self, company_id: str, company_name: str, request_type: str, sent_on: date | None = None, notes: str = ""
    ) -> int:
        sent_on = sent_on or date.today()
        cur = self.conn.execute(
            "INSERT INTO requests (company_id, company_name, request_type, sent_on, notes) VALUES (?, ?, ?, ?, ?)",
            (company_id, company_name, request_type, sent_on.isoformat(), notes),
        )
        self.conn.commit()
        return int(cur.lastrowid)

    def update_status(self, request_id: int, status: str) -> None:
        if status not in STATUSES:
            raise ValueError(f"status must be one of {STATUSES}")
        cur = self.conn.execute("UPDATE requests SET status = ? WHERE id = ?", (status, request_id))
        if cur.rowcount == 0:
            raise KeyError(f"no request with id {request_id}")
        self.conn.commit()

    def all(self) -> list[TrackedRequest]:
        rows = self.conn.execute(
            "SELECT id, company_id, company_name, request_type, sent_on, status, notes "
            "FROM requests ORDER BY sent_on, id"
        ).fetchall()
        return [TrackedRequest(r[0], r[1], r[2], r[3], date.fromisoformat(r[4]), r[5], r[6]) for r in rows]
