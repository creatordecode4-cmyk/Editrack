"""Step 2: PubChem PUG-REST client.

Every limit in this file comes from PubChem's own documentation as recorded in
docs/data_sources.md on 2026-12-31. Nothing is taken from memory.

Behaviour, in the order it is applied to each request:

  1. Cache.     The full request URL is the cache key. A URL that has been
                answered before is served from disk and never touches the network.
  2. Ceiling.   Never more than 5 requests per second (PubChem's usage policy).
  3. Throttle.  PubChem's X-Throttling-Control header is read on every response
                and overrides the fixed rate:
                    Green         -> continue
                    Yellow        -> halve the request rate
                    Red or Black  -> stop sending, back off exponentially
                    block list    -> stop completely (PubChemBlockedError)
  4. Retries.   Only HTTP 5xx and timeouts / connection errors are retried,
                with exponential backoff and a cap. A 4xx is never retried.
"""

import hashlib
import json
import re
import time
from dataclasses import dataclass
from pathlib import Path

import httpx

from asthma_platform import config
from asthma_platform.db import utc_now

BASE_URL = "https://pubchem.ncbi.nlm.nih.gov/rest/pug/"
SOURCE_DB = "PubChem"

# PubChem usage policy: "not make more than 5 requests per second".
MAX_REQUESTS_PER_SECOND = 5
BASE_INTERVAL_SECONDS = 1.0 / MAX_REQUESTS_PER_SECOND
# Slowest rate the client will fall to while PubChem keeps answering Yellow.
MAX_INTERVAL_SECONDS = 60.0
# After this many Green answers in a row the client returns to the ceiling rate.
GREENS_BEFORE_RESTORING_RATE = 20

# PubChem: "a standard time limit of 30 seconds per web service request".
REQUEST_TIMEOUT_SECONDS = 35.0

# Retries for HTTP 5xx and timeouts.
MAX_ATTEMPTS = 5
RETRY_BACKOFF_START_SECONDS = 2.0
RETRY_BACKOFF_CAP_SECONDS = 60.0

# Pauses after a Red or Black throttle status.
THROTTLE_BACKOFF_START_SECONDS = 10.0
THROTTLE_BACKOFF_CAP_SECONDS = 300.0
MAX_THROTTLE_STOPS_IN_A_ROW = 6

# CIDs per request when batching as a comma-separated list. Keeps the URL short
# enough for a GET request, so the URL can remain the cache key.
MAX_CIDS_PER_REQUEST = 100

THROTTLE_HEADER = "X-Throttling-Control"
SEVERITY = {"green": 0, "yellow": 1, "red": 2, "black": 3}


class PubChemError(Exception):
    """Base class for PubChem client errors."""


class PubChemRequestError(PubChemError):
    """PubChem answered with a 4xx status. These are never retried."""

    def __init__(self, status_code: int, url: str, body: str):
        super().__init__(f"PubChem HTTP {status_code} for {url}: {body[:300]}")
        self.status_code = status_code
        self.url = url
        self.body = body


class PubChemUnavailableError(PubChemError):
    """Still failing with 5xx or timeouts after every allowed retry."""


class PubChemThrottledError(PubChemError):
    """PubChem kept reporting Red or Black. The client has stopped."""


class PubChemBlockedError(PubChemError):
    """PubChem reports that this network address is on its block list."""


@dataclass
class ThrottleStatus:
    """Parsed X-Throttling-Control header."""

    raw: str | None
    request_count: str | None = None   # this client's request count usage
    request_time: str | None = None    # this client's request time usage
    service: str | None = None         # load on the PubChem server
    message: str | None = None

    @property
    def worst(self) -> str | None:
        """The most severe of the three indicators (PubChem: act on the worst case)."""
        known = [s for s in (self.request_count, self.request_time, self.service) if s in SEVERITY]
        if not known:
            return None
        return max(known, key=lambda state: SEVERITY[state])

    @property
    def blocked(self) -> bool:
        text = (self.message or "").lower()
        return "blacklist" in text or "block list" in text or "blocked" in text


def parse_throttle_header(value: str | None) -> ThrottleStatus:
    """Parse e.g. 'Request Count status: Green (0%), Request Time status: Green (0%),
    Service status: Green (20%)' with an optional trailing 'Message: ...'."""
    status = ThrottleStatus(raw=value)
    if not value:
        return status
    for label, attribute in (
        ("Request Count", "request_count"),
        ("Request Time", "request_time"),
        ("Service", "service"),
    ):
        match = re.search(rf"{label} status:\s*([A-Za-z]+)", value)
        if match:
            setattr(status, attribute, match.group(1).lower())
    match = re.search(r"Message:\s*(.*)$", value)
    if match:
        status.message = match.group(1).strip()
    return status


@dataclass
class PubChemResponse:
    """One PubChem answer, with what is needed to record provenance."""

    url: str               # full request URL (also the cache key)
    status_code: int
    text: str
    retrieved_at: str      # UTC time the answer came off the network
    from_cache: bool
    throttle_header: str | None

    def json(self):
        return json.loads(self.text)


def batch_cids(cids: list[int], size: int = MAX_CIDS_PER_REQUEST) -> list[list[int]]:
    """Split CIDs into groups small enough for one comma-separated request."""
    return [cids[start:start + size] for start in range(0, len(cids), size)]


class PubChemClient:
    def __init__(
        self,
        cache_dir: Path = config.CACHE_DIR / "pubchem",
        http_client: httpx.Client | None = None,
        sleep=time.sleep,
        clock=time.monotonic,
    ):
        self.cache_dir = cache_dir
        self._http = http_client or httpx.Client(timeout=httpx.Timeout(REQUEST_TIMEOUT_SECONDS))
        self._sleep = sleep
        self._clock = clock
        self._interval = BASE_INTERVAL_SECONDS
        self._not_before = 0.0          # earliest clock time for the next network request
        self._greens_in_a_row = 0
        self._throttle_stops_in_a_row = 0
        self.network_requests = 0       # how many requests actually went to PubChem
        self._blocked_reason: str | None = None  # set once PubChem says this address is blocked
        self.last_throttle: ThrottleStatus | None = None

    # ----- cache ---------------------------------------------------------

    def _cache_path(self, url: str) -> Path:
        key = hashlib.sha256(url.encode("utf-8")).hexdigest()
        return self.cache_dir / key[:2] / f"{key}.json"

    def _read_cache(self, url: str) -> PubChemResponse | None:
        path = self._cache_path(url)
        if not path.exists():
            return None
        entry = json.loads(path.read_text(encoding="utf-8"))
        if entry["url"] != url:  # would only happen on a hash collision
            return None
        return PubChemResponse(url, entry["status_code"], entry["text"], entry["retrieved_at"], True,
                               entry["throttle_header"])

    def _write_cache(self, response: PubChemResponse) -> None:
        path = self._cache_path(response.url)
        path.parent.mkdir(parents=True, exist_ok=True)
        entry = {
            "url": response.url,
            "status_code": response.status_code,
            "retrieved_at": response.retrieved_at,
            "throttle_header": response.throttle_header,
            "text": response.text,
        }
        temporary = path.with_suffix(".tmp")
        temporary.write_text(json.dumps(entry), encoding="utf-8")
        temporary.rename(path)

    # ----- rate control --------------------------------------------------

    def _wait_for_turn(self) -> None:
        now = self._clock()
        if now < self._not_before:
            self._sleep(self._not_before - now)

    def _apply_throttle(self, status: ThrottleStatus) -> None:
        """Adjust the request rate from PubChem's live signal."""
        self.last_throttle = status
        if status.blocked:
            self._blocked_reason = (
                "PubChem refused the request: this network address is on PubChem's block list "
                f"({status.raw!r}). The client has stopped and sends nothing further."
            )
            raise PubChemBlockedError(self._blocked_reason)
        worst = status.worst
        pause = self._interval
        if worst == "green":
            self._throttle_stops_in_a_row = 0
            self._greens_in_a_row += 1
            if self._greens_in_a_row >= GREENS_BEFORE_RESTORING_RATE:
                self._interval = BASE_INTERVAL_SECONDS
            pause = self._interval
        elif worst == "yellow":
            self._throttle_stops_in_a_row = 0
            self._greens_in_a_row = 0
            self._interval = min(self._interval * 2, MAX_INTERVAL_SECONDS)  # halve the rate
            pause = self._interval
        elif worst in ("red", "black"):
            self._greens_in_a_row = 0
            self._throttle_stops_in_a_row += 1
            if self._throttle_stops_in_a_row > MAX_THROTTLE_STOPS_IN_A_ROW:
                raise PubChemThrottledError(
                    f"PubChem reported {worst} {self._throttle_stops_in_a_row} times in a row "
                    f"({status.raw!r}). The client has stopped."
                )
            self._interval = min(self._interval * 2, MAX_INTERVAL_SECONDS)
            pause = min(
                THROTTLE_BACKOFF_START_SECONDS * 2 ** (self._throttle_stops_in_a_row - 1),
                THROTTLE_BACKOFF_CAP_SECONDS,
            )
        self._not_before = self._clock() + max(pause, self._interval)

    # ----- requests ------------------------------------------------------

    def get(self, path: str) -> PubChemResponse:
        """GET BASE_URL + path. Served from the cache when the URL was seen before."""
        url = BASE_URL + path.lstrip("/")
        cached = self._read_cache(url)
        if cached is not None:
            if 400 <= cached.status_code < 500:
                raise PubChemRequestError(cached.status_code, url, cached.text)
            return cached

        if self._blocked_reason is not None:
            # Blocked earlier in this session: do not send anything else to PubChem.
            raise PubChemBlockedError(self._blocked_reason)

        retry_backoff = RETRY_BACKOFF_START_SECONDS
        last_problem = ""
        for attempt in range(1, MAX_ATTEMPTS + 1):
            self._wait_for_turn()
            self.network_requests += 1
            try:
                raw = self._http.get(url, headers={"User-Agent": config.USER_AGENT})
            except (httpx.TimeoutException, httpx.TransportError) as exc:
                last_problem = f"{type(exc).__name__}: {exc}"
                self._not_before = self._clock() + retry_backoff
                retry_backoff = min(retry_backoff * 2, RETRY_BACKOFF_CAP_SECONDS)
                continue

            throttle_header = raw.headers.get(THROTTLE_HEADER)
            self._apply_throttle(parse_throttle_header(throttle_header))

            if raw.status_code >= 500:
                last_problem = f"HTTP {raw.status_code}"
                self._not_before = max(self._not_before, self._clock() + retry_backoff)
                retry_backoff = min(retry_backoff * 2, RETRY_BACKOFF_CAP_SECONDS)
                continue

            response = PubChemResponse(url, raw.status_code, raw.text, utc_now(), False, throttle_header)
            self._write_cache(response)
            if 400 <= raw.status_code < 500:
                raise PubChemRequestError(raw.status_code, url, raw.text)
            return response

        raise PubChemUnavailableError(f"PubChem still failing after {MAX_ATTEMPTS} attempts ({last_problem}): {url}")

    def compound_properties(self, cids: list[int], properties: list[str]) -> list[PubChemResponse]:
        """Property table for many CIDs, batched as comma-separated lists.

        Returns one response per batch. Each carries its URL and retrieval time,
        which together with the CID are the provenance of every value in it.
        """
        property_list = ",".join(properties)
        responses = []
        for group in batch_cids(cids):
            cid_list = ",".join(str(cid) for cid in group)
            responses.append(self.get(f"compound/cid/{cid_list}/property/{property_list}/JSON"))
        return responses

    def cids_for_inchikey(self, inchikey: str) -> PubChemResponse:
        """CIDs that PubChem lists for one full InChIKey."""
        return self.get(f"compound/inchikey/{inchikey}/cids/JSON")
