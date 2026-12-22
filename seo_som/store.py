"""Saves settings and dismissals in a small SQLite file."""

import json
import os
import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Any

SCHEMA = "CREATE TABLE IF NOT EXISTS state (kind TEXT, id TEXT, value TEXT, PRIMARY KEY (kind, id))"


class Store:
    def __init__(self, path: str | Path | None = None):
        self.path = Path(path or os.environ.get("SEO_SOM_DB", ".sandbox/seo_som.db"))
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._run(SCHEMA)

    def _run(self, sql: str, args: tuple = ()) -> list[tuple]:
        with closing(sqlite3.connect(self.path)) as db, db:
            return db.execute(sql, args).fetchall()

    def all(self, kind: str) -> dict[str, Any]:
        rows = self._run("SELECT id, value FROM state WHERE kind = ? ORDER BY rowid", (kind,))
        return {key: json.loads(value) for key, value in rows}

    def put(self, kind: str, key: str, value: Any) -> None:
        self._run("INSERT INTO state VALUES (?, ?, ?) ON CONFLICT (kind, id) DO UPDATE SET value = excluded.value", (kind, key, json.dumps(value)))

    def delete(self, kind: str, key: str) -> None:
        self._run("DELETE FROM state WHERE kind = ? AND id = ?", (kind, key))
