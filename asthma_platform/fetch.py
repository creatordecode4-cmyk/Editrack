"""Resumable, checksummed file download.

Rules:
  * A file that is already on disk and matches its expected SHA-256 is never
    downloaded again.
  * A partial download (<name>.part) is resumed with an HTTP Range request.
  * A finished download is only accepted if its SHA-256 matches the checksum
    published by the source. A mismatch deletes the file and raises.
"""

import hashlib
import json
import time
from dataclasses import dataclass
from pathlib import Path

import httpx

from asthma_platform import config
from asthma_platform.db import utc_now

CHUNK_BYTES = 1024 * 1024
# Give up after this many attempts IN A ROW that add no bytes. An attempt that
# makes progress resets the count, so a large file survives many short cuts.
MAX_ATTEMPTS_WITHOUT_PROGRESS = 5
BACKOFF_START_SECONDS = 2.0
BACKOFF_CAP_SECONDS = 60.0


class ChecksumMismatchError(Exception):
    """The downloaded file does not match the checksum published by the source."""


@dataclass
class FetchResult:
    path: Path
    url: str
    sha256: str
    sha256_expected: str | None
    size_bytes: int
    retrieved_at: str
    downloaded_now: bool  # False when the file was already present and valid


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(CHUNK_BYTES):
            digest.update(chunk)
    return digest.hexdigest()


def published_sha256(checksums_text: str, file_name: str) -> str | None:
    """Look a file up in a '<sha256><whitespace><file name>' checksum listing."""
    for line in checksums_text.splitlines():
        parts = line.split()
        if len(parts) == 2 and parts[1] == file_name and len(parts[0]) == 64:
            return parts[0].lower()
    return None


def _meta_path(dest: Path) -> Path:
    return dest.with_name(dest.name + ".meta.json")


def _read_meta(dest: Path) -> dict | None:
    meta = _meta_path(dest)
    if not meta.exists():
        return None
    return json.loads(meta.read_text(encoding="utf-8"))


def _download_with_resume(url: str, part: Path, client: httpx.Client) -> None:
    """Download url into part, continuing from whatever part already holds."""
    stalled_attempts = 0
    backoff = BACKOFF_START_SECONDS
    while True:
        already = part.stat().st_size if part.exists() else 0
        headers = {"Range": f"bytes={already}-"} if already else {}
        try:
            with client.stream("GET", url, headers=headers) as response:
                if response.status_code == 416 and already:
                    # Server says there is nothing after 'already' bytes: the part is complete.
                    return
                if 400 <= response.status_code < 500:
                    raise RuntimeError(f"HTTP {response.status_code} for {url} - not retried")
                if response.status_code >= 500:
                    raise httpx.TransportError(f"HTTP {response.status_code}")
                # 206 = server honoured the range, append. 200 = it sent the whole file, start over.
                mode = "ab" if response.status_code == 206 else "wb"
                with part.open(mode) as handle:
                    # No chunk size: write bytes as they arrive, so a cut connection loses nothing.
                    for chunk in response.iter_bytes():
                        handle.write(chunk)
            return
        except (httpx.TransportError, httpx.TimeoutException) as exc:
            now = part.stat().st_size if part.exists() else 0
            if now > already:
                stalled_attempts = 0
                backoff = BACKOFF_START_SECONDS
            else:
                stalled_attempts += 1
            if stalled_attempts >= MAX_ATTEMPTS_WITHOUT_PROGRESS:
                raise RuntimeError(
                    f"Download made no progress in {stalled_attempts} attempts in a row: {url}: {exc}. "
                    f"{now:,} bytes are kept in {part.name}; running again resumes from there."
                ) from exc
            print(f"  download interrupted at {now:,} bytes ({type(exc).__name__}); resuming in {backoff:.0f}s")
            time.sleep(backoff)
            backoff = min(backoff * 2, BACKOFF_CAP_SECONDS)


def fetch(url: str, dest: Path, expected_sha256: str | None, client: httpx.Client | None = None) -> FetchResult:
    """Make sure dest holds the file at url. Downloads only if needed."""
    dest.parent.mkdir(parents=True, exist_ok=True)

    if dest.exists():
        actual = sha256_of(dest)
        meta = _read_meta(dest)
        valid = (actual == expected_sha256) if expected_sha256 else (meta is not None and meta["sha256"] == actual)
        if valid and meta is not None:
            return FetchResult(dest, meta["url"], actual, expected_sha256, dest.stat().st_size, meta["retrieved_at"], False)
        print(f"  {dest.name} is on disk but not valid (sha256 {actual}); downloading it again")
        dest.unlink()

    own_client = client is None
    if own_client:
        client = httpx.Client(
            headers={"User-Agent": config.USER_AGENT},
            timeout=httpx.Timeout(60.0, connect=30.0),
            follow_redirects=True,
        )
    part = dest.with_name(dest.name + ".part")
    try:
        _download_with_resume(url, part, client)
    finally:
        if own_client:
            client.close()

    actual = sha256_of(part)
    if expected_sha256 and actual != expected_sha256:
        part.unlink()
        raise ChecksumMismatchError(
            f"{dest.name}: sha256 {actual} does not match the published {expected_sha256}. Partial file deleted."
        )
    part.rename(dest)
    retrieved_at = utc_now()
    _meta_path(dest).write_text(
        json.dumps(
            {"url": url, "sha256": actual, "sha256_expected": expected_sha256,
             "size_bytes": dest.stat().st_size, "retrieved_at": retrieved_at},
            indent=2,
        ),
        encoding="utf-8",
    )
    return FetchResult(dest, url, actual, expected_sha256, dest.stat().st_size, retrieved_at, True)
