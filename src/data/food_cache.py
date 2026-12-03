"""Local cache of the last good food-search answer for each query (CCCS 106 API5).

A small SQLite file in the user data folder, so food search still shows useful results without internet,
labelled with when they were fetched ("last updated"). Food names and nutrition aren't personal data.
Every query uses ? placeholders: no SQL is ever built from text.
"""
import json
import sqlite3
from datetime import UTC, datetime
from pathlib import Path

SCHEMA = """CREATE TABLE IF NOT EXISTS food_search_cache (
    query      TEXT PRIMARY KEY,   -- the search text, lower-cased and trimmed
    results    TEXT NOT NULL,      -- the foods, as JSON
    fetched_at TEXT NOT NULL       -- when the API answered, ISO 8601 in UTC
)"""


def _key(query: str) -> str:
    """The same search typed differently ("Rice ", "rice") shares one cache row."""
    return " ".join(query.split()).casefold()


class FoodCache:
    """Read and write cached search results. The only code that touches food_cache.db."""

    def __init__(self, path: Path | str):
        self.path = str(path)
        self._run(SCHEMA)  # created on first run

    def _run(self, sql: str, params: tuple = ()) -> tuple | None:
        """Run one parameterized statement in its own short transaction, and always close the file."""
        db = sqlite3.connect(self.path)
        try:
            db.execute("PRAGMA foreign_keys = ON")
            with db:  # commits on success, rolls back on error
                return db.execute(sql, params).fetchone()
        finally:
            db.close()

    def put(self, query: str, results: list[dict], fetched_at: datetime | None = None) -> None:
        """Remember the latest good answer for a query, replacing an older one."""
        stamp = (fetched_at or datetime.now(UTC)).isoformat()
        self._run("INSERT INTO food_search_cache (query, results, fetched_at) VALUES (?, ?, ?) "
                  "ON CONFLICT(query) DO UPDATE SET results = excluded.results, fetched_at = excluded.fetched_at",
                  (_key(query), json.dumps(results), stamp))

    def get(self, query: str) -> tuple[list[dict], datetime] | None:
        """The cached foods and when they were fetched, or None if this query was never answered."""
        row = self._run("SELECT results, fetched_at FROM food_search_cache WHERE query = ?", (_key(query),))
        if row is None:
            return None
        try:
            return json.loads(row[0]), datetime.fromisoformat(row[1])
        except ValueError:  # a damaged row is treated as no cache, never as a crash
            return None
