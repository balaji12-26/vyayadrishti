"""Local storage: bills saved in one SQLite file on this computer.

- The file sits in the project folder (vyayadrishti.db, listed in .gitignore).
  Set the environment variable VYAYADRISHTI_DB to use another path (tests do).
- Saved: each bill's fields as entered, and each field's source. The synthetic
  flag is a bill field, so it is kept.
- Never saved: tonnage (entry.SESSION_ONLY_FIELDS) or the milling charge, which
  is not a bill field at all.
- Nothing here confirms a bill. Loaded bills go back to the review table and
  must be checked and confirmed again before any figure is shown.
- Deleted content is overwritten (secure_delete) and the file is compacted
  (VACUUM), so deleted values cannot be read back from the file.
"""
import os
import sqlite3
from pathlib import Path

import entry as en

DEFAULT_PATH = Path(__file__).with_name("vyayadrishti.db")
SCHEMA = """
CREATE TABLE IF NOT EXISTS bills (
    id INTEGER PRIMARY KEY,
    position INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS bill_fields (
    bill_id INTEGER NOT NULL REFERENCES bills(id) ON DELETE CASCADE,
    field TEXT NOT NULL,
    value TEXT NOT NULL,
    source TEXT NOT NULL,
    PRIMARY KEY (bill_id, field)
);
"""


def db_path() -> Path:
    return Path(os.environ.get("VYAYADRISHTI_DB") or DEFAULT_PATH)


def _connect(path=None) -> sqlite3.Connection:
    con = sqlite3.connect(str(path or db_path()), isolation_level=None)   # explicit transactions
    con.execute("PRAGMA journal_mode = DELETE")    # no write-ahead log left beside the file
    con.execute("PRAGMA secure_delete = ON")       # deleted content is overwritten with zeros
    con.execute("PRAGMA foreign_keys = ON")
    con.executescript(SCHEMA)
    return con


def _compact(con: sqlite3.Connection) -> None:
    con.execute("VACUUM")                          # rebuild the file; reclaim the space


def save_all(entries: list, path=None) -> int:
    """Replace everything saved with these entries. Returns the number of bills saved.
    Session-only fields (tonnage) are blanked before anything is written."""
    con = _connect(path)
    try:
        con.execute("BEGIN")
        con.execute("DELETE FROM bill_fields")
        con.execute("DELETE FROM bills")
        for position, e in enumerate(entries):
            safe = en.storable(e)
            cur = con.execute("INSERT INTO bills (position) VALUES (?)", (position,))
            con.executemany(
                "INSERT INTO bill_fields (bill_id, field, value, source) VALUES (?, ?, ?, ?)",
                [(cur.lastrowid, k, v, safe["sources"][k]) for k, v in safe["values"].items()
                 if v != "" and safe["sources"][k] is not None])
        con.execute("COMMIT")
        _compact(con)
        return len(entries)
    except Exception:
        if con.in_transaction:
            con.execute("ROLLBACK")
        raise
    finally:
        con.close()


def load_all(path=None) -> list:
    """Saved bills as review-table entries. They carry no confirmation."""
    if not Path(path or db_path()).exists():
        return []
    con = _connect(path)
    try:
        out = []
        for (bill_id,) in con.execute("SELECT id FROM bills ORDER BY position, id").fetchall():
            values = {k: "" for k in en.FIELD_ORDER}
            sources = {k: None for k in en.FIELD_ORDER}
            for field, value, source in con.execute(
                    "SELECT field, value, source FROM bill_fields WHERE bill_id = ?", (bill_id,)):
                if field in values and field not in en.SESSION_ONLY_FIELDS \
                        and source in en.SOURCES:
                    values[field], sources[field] = value, source
            out.append({"values": values, "sources": sources})
        return out
    finally:
        con.close()


def count(path=None) -> int:
    if not Path(path or db_path()).exists():
        return 0
    con = _connect(path)
    try:
        return con.execute("SELECT COUNT(*) FROM bills").fetchone()[0]
    finally:
        con.close()


def delete_all(path=None) -> None:
    """Remove every saved row, overwrite the freed pages and compact the file."""
    con = _connect(path)
    try:
        con.execute("BEGIN")
        con.execute("DELETE FROM bill_fields")
        con.execute("DELETE FROM bills")
        con.execute("COMMIT")
        _compact(con)
    finally:
        con.close()
