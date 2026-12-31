"""Step 1 tests: download rules, release-note parsing and the row-count check.

No network is used. The HTTP server is simulated with httpx.MockTransport and
the "ChEMBL file" is a small made-up table of placeholder text (not chemistry).
"""

import gzip
import hashlib

import httpx
import pytest

from asthma_platform import db, fetch, load_chembl

RELEASE_NOTES_SAMPLE = """ChEMBL database version ChEMBL99 release notes

# This version of the database, prepared on 01/01/2000 contains:

        1,234 compounds (of which 3 have mol files)
        5,678 compound records (non-unique compounds)
        91,011 activities
        1,213 assays
        141 targets
        516 documents
"""

# Placeholder rows. The loader must store whatever text the file holds, unchanged.
ROWS = [
    ("ID1", "structure-text-1", "inchi-text-1", "key-text-1"),
    ("ID2", "structure-text-2", "", "key-text-2"),
    ("ID3", "structure text with spaces ", "inchi-text-3", "key-text-3"),
]


def make_chemreps(path, rows=ROWS):
    lines = ["\t".join(load_chembl.EXPECTED_HEADER)] + ["\t".join(row) for row in rows]
    path.write_bytes(gzip.compress(("\n".join(lines) + "\n").encode("utf-8")))
    return path


class CutOffStream(httpx.SyncByteStream):
    """Sends some bytes, then drops the connection."""

    def __init__(self, data):
        self.data = data

    def __iter__(self):
        yield self.data
        raise httpx.ReadError("connection dropped")


def make_server(payload, cut_first_response_after=None):
    """A fake file server that honours Range requests and records every request."""
    seen = []

    def handler(request):
        seen.append(request.headers.get("range"))
        start = 0
        if request.headers.get("range"):
            start = int(request.headers["range"].removeprefix("bytes=").rstrip("-"))
        body = payload[start:]
        status = 206 if start else 200
        if cut_first_response_after is not None and len(seen) == 1:
            return httpx.Response(status, stream=CutOffStream(body[:cut_first_response_after]))
        return httpx.Response(status, content=body)

    return httpx.Client(transport=httpx.MockTransport(handler)), seen


def test_download_is_verified_against_published_checksum(tmp_path):
    payload = b"0123456789" * 1000
    client, seen = make_server(payload)
    expected = hashlib.sha256(payload).hexdigest()
    result = fetch.fetch("https://example.org/file.gz", tmp_path / "file.gz", expected, client)
    assert result.downloaded_now is True
    assert result.sha256 == expected
    assert result.size_bytes == len(payload)
    assert (tmp_path / "file.gz").read_bytes() == payload
    assert len(seen) == 1


def test_valid_file_on_disk_is_never_downloaded_again(tmp_path):
    payload = b"abc" * 500
    client, seen = make_server(payload)
    expected = hashlib.sha256(payload).hexdigest()
    first = fetch.fetch("https://example.org/file.gz", tmp_path / "file.gz", expected, client)
    second = fetch.fetch("https://example.org/file.gz", tmp_path / "file.gz", expected, client)
    assert len(seen) == 1, "the second call must not touch the network"
    assert second.downloaded_now is False
    assert second.retrieved_at == first.retrieved_at
    assert second.sha256 == expected


def test_interrupted_download_resumes_with_a_range_request(tmp_path, monkeypatch):
    monkeypatch.setattr(fetch.time, "sleep", lambda seconds: None)
    payload = bytes(range(256)) * 400
    client, seen = make_server(payload, cut_first_response_after=30_000)
    expected = hashlib.sha256(payload).hexdigest()
    result = fetch.fetch("https://example.org/file.gz", tmp_path / "file.gz", expected, client)
    assert seen == [None, "bytes=30000-"]
    assert result.sha256 == expected
    assert (tmp_path / "file.gz").read_bytes() == payload


def test_checksum_mismatch_fails_loudly_and_keeps_nothing(tmp_path):
    client, _ = make_server(b"not the file that was published")
    with pytest.raises(fetch.ChecksumMismatchError):
        fetch.fetch("https://example.org/file.gz", tmp_path / "file.gz", "0" * 64, client)
    assert not (tmp_path / "file.gz").exists()
    assert not (tmp_path / "file.gz.part").exists()


def test_http_4xx_is_not_retried(tmp_path):
    calls = []

    def handler(request):
        calls.append(1)
        return httpx.Response(404)

    client = httpx.Client(transport=httpx.MockTransport(handler))
    with pytest.raises(RuntimeError, match="404"):
        fetch.fetch("https://example.org/missing.gz", tmp_path / "missing.gz", None, client)
    assert len(calls) == 1


def test_published_sha256_lookup():
    text = "SHA256\tfile\n\n" + "a" * 64 + "\tone.gz\n" + "b" * 64 + "\ttwo.gz\n"
    assert fetch.published_sha256(text, "two.gz") == "b" * 64
    assert fetch.published_sha256(text, "three.gz") is None


def test_release_notes_figures_are_parsed():
    figures = load_chembl.parse_release_notes(RELEASE_NOTES_SAMPLE)
    assert figures == {
        "compounds": 1234,
        "compounds_with_mol_files": 3,
        "activities": 91011,
        "assays": 1213,
        "targets": 141,
        "documents": 516,
    }


def test_release_notes_without_the_count_line_are_rejected():
    with pytest.raises(ValueError):
        load_chembl.parse_release_notes("no counts in here")


def _fetch_result(path, url="https://example.org/" ):
    return fetch.FetchResult(path, url + path.name, fetch.sha256_of(path), None, path.stat().st_size,
                             "2000-01-01T00:00:00Z", True)


def _load(tmp_path, rows=ROWS, notes_text=RELEASE_NOTES_SAMPLE):
    chemreps = make_chemreps(tmp_path / "chembl_99_chemreps.txt.gz", rows)
    notes = tmp_path / "notes.txt"
    notes.write_text(notes_text, encoding="utf-8")
    checksums = tmp_path / "checksums.txt"
    checksums.write_text("", encoding="utf-8")
    conn = db.connect(tmp_path / "test.sqlite")
    outcome = load_chembl.load(conn, _fetch_result(chemreps), _fetch_result(checksums), _fetch_result(notes))
    return conn, outcome


def test_rows_are_loaded_unmodified_one_per_source_row(tmp_path):
    conn, outcome = _load(tmp_path)
    stored = [tuple(row)[:5] for row in conn.execute("SELECT * FROM source_chembl_chemreps ORDER BY source_row_number")]
    assert stored == [(number, *row) for number, row in enumerate(ROWS, start=1)]
    assert outcome["matches"] is True
    assert outcome["rows_in_file"] == outcome["rows_loaded"] == outcome["rows_expected"] == 3


def test_ingestion_log_records_url_sha256_size_and_time(tmp_path):
    conn, _ = _load(tmp_path)
    log = conn.execute("SELECT * FROM ingestion_log").fetchone()
    assert log["download_url"] == "https://example.org/chembl_99_chemreps.txt.gz"
    assert len(log["sha256"]) == 64
    assert log["file_size_bytes"] > 0
    assert log["retrieved_at"] == "2000-01-01T00:00:00Z"
    assert log["rows_loaded"] == log["rows_in_file"] == log["rows_expected"] == 3
    assert log["count_check"] == "match"


def test_row_count_mismatch_is_detected_and_recorded(tmp_path):
    conn, outcome = _load(tmp_path, rows=ROWS[:2])  # release notes say 3, file has 2
    assert outcome["matches"] is False
    assert conn.execute("SELECT count_check FROM ingestion_log").fetchone()[0] == "mismatch"


def test_row_with_wrong_number_of_fields_is_rejected(tmp_path):
    with pytest.raises(ValueError, match="fields"):
        _load(tmp_path, rows=[("ID1", "only", "three")])
