import hashlib

import pytest

from nomad_hi.archive import list_captures, register_capture


def test_catalogue_indexes_capture_and_preserves_metadata(tmp_path):
    raw_path = tmp_path / "nomad_test.cu8"
    raw_bytes = bytes((127, 128, 0, 255))
    raw_path.write_bytes(raw_bytes)
    metadata = {
        "session_id": "session-1",
        "start_utc": "2026-12-10T12:00:00+00:00",
        "end_utc": "2026-12-10T12:00:01+00:00",
        "operator": "observer",
        "target_name": "Cygnus",
        "center_frequency_hz": 1_420_405_751.768,
        "sample_rate_hz": 2_400_000.0,
        "duration_s": 1.0,
        "sample_count": 2,
        "sha256": hashlib.sha256(raw_bytes).hexdigest(),
        "coordinates": {"galactic_longitude_deg": 80.0},
    }

    database_path = tmp_path / "catalogue" / "nomad.sqlite3"
    register_capture(database_path, raw_path, metadata)

    captures = list_captures(database_path)
    assert len(captures) == 1
    assert captures[0]["session_id"] == "session-1"
    assert captures[0]["target_name"] == "Cygnus"
    assert captures[0]["metadata"]["coordinates"]["galactic_longitude_deg"] == 80.0
    assert captures[0]["raw_file"] == str(raw_path.resolve())
    assert raw_path.read_bytes() == raw_bytes


def test_catalogue_rejects_missing_integrity_metadata(tmp_path):
    raw_path = tmp_path / "nomad_test.cu8"
    raw_path.write_bytes(bytes((127, 128)))

    with pytest.raises(ValueError, match="sha256"):
        register_capture(
            tmp_path / "nomad.sqlite3",
            raw_path,
            {
                "session_id": "session-1",
                "start_utc": "2026-12-10T12:00:00+00:00",
                "center_frequency_hz": 1_420_405_751.768,
                "sample_rate_hz": 2_400_000.0,
                "duration_s": 1.0,
                "sample_count": 1,
            },
        )

    assert not (tmp_path / "nomad.sqlite3").exists()
