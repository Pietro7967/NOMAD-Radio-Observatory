"""SQLite index for immutable NOMAD capture files and their metadata."""
from __future__ import annotations

import json
import re
import sqlite3
from pathlib import Path


_SCHEMA = """
CREATE TABLE IF NOT EXISTS sessions (
    session_id TEXT PRIMARY KEY,
    start_utc TEXT NOT NULL,
    end_utc TEXT,
    operator TEXT,
    target_name TEXT,
    center_frequency_hz REAL NOT NULL,
    sample_rate_hz REAL NOT NULL,
    duration_s REAL NOT NULL,
    sample_count INTEGER NOT NULL,
    raw_file TEXT NOT NULL,
    sha256 TEXT NOT NULL,
    metadata_json TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS sessions_start_utc ON sessions(start_utc DESC);
"""


def register_capture(database_path, raw_path, metadata):
    """Add a completed capture to the local catalogue without modifying its data."""
    database_path = Path(database_path)
    raw_path = Path(raw_path).expanduser().resolve()
    if not raw_path.is_file():
        raise FileNotFoundError(f"capture file does not exist: {raw_path}")
    if not isinstance(metadata, dict):
        raise ValueError("capture metadata must be a JSON object")

    required = (
        "session_id",
        "start_utc",
        "center_frequency_hz",
        "sample_rate_hz",
        "duration_s",
        "sample_count",
        "sha256",
    )
    missing = [key for key in required if key not in metadata or metadata[key] is None]
    if missing:
        raise ValueError(f"capture metadata is missing required fields: {', '.join(missing)}")
    if not re.fullmatch(r"[0-9a-fA-F]{64}", str(metadata["sha256"])):
        raise ValueError("capture metadata contains an invalid SHA-256 checksum")

    database_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(database_path) as connection:
        connection.executescript(_SCHEMA)
        connection.execute(
            """
            INSERT INTO sessions (
                session_id, start_utc, end_utc, operator, target_name,
                center_frequency_hz, sample_rate_hz, duration_s, sample_count,
                raw_file, sha256, metadata_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                str(metadata["session_id"]),
                str(metadata["start_utc"]),
                metadata.get("end_utc"),
                metadata.get("operator"),
                metadata.get("target_name"),
                float(metadata["center_frequency_hz"]),
                float(metadata["sample_rate_hz"]),
                float(metadata["duration_s"]),
                int(metadata["sample_count"]),
                str(raw_path),
                str(metadata["sha256"]).lower(),
                json.dumps(metadata, allow_nan=False, sort_keys=True),
            ),
        )


def list_captures(database_path):
    """Return indexed captures, newest first; do not create an empty catalogue."""
    database_path = Path(database_path)
    if not database_path.is_file():
        return []

    with sqlite3.connect(database_path) as connection:
        connection.row_factory = sqlite3.Row
        rows = connection.execute(
            """
            SELECT session_id, start_utc, end_utc, operator, target_name,
                   center_frequency_hz, sample_rate_hz, duration_s,
                   sample_count, raw_file, sha256, metadata_json
            FROM sessions
            ORDER BY start_utc DESC
            """
        ).fetchall()
    captures = []
    for row in rows:
        capture = dict(row)
        capture["metadata"] = json.loads(capture.pop("metadata_json"))
        captures.append(capture)
    return captures
