"""Step 2 tests for the PubChem client. No network: PubChem is simulated with
httpx.MockTransport and time is simulated with a fake clock."""

import httpx
import pytest

from asthma_platform import config, pubchem

GREEN = "Request Count status: Green (0%), Request Time status: Green (0%), Service status: Green (20%)"
YELLOW = "Request Count status: Yellow (60%), Request Time status: Green (0%), Service status: Green (20%)"
RED = "Request Count status: Green (10%), Request Time status: Red (80%), Service status: Green (20%)"
BLACK_SERVICE = "Request Count status: Green (0%), Request Time status: Green (0%), Service status: Black (99%)"
# The header a real call returned on 2026-12-31 (see docs/data_sources.md).
BLOCKED = GREEN + ", Message: On the blacklist. (2812782499)"


class FakeTime:
    """A clock that only moves when the client sleeps."""

    def __init__(self):
        self.now = 1000.0
        self.sleeps = []

    def clock(self):
        return self.now

    def sleep(self, seconds):
        self.sleeps.append(seconds)
        self.now += seconds


def make_client(tmp_path, answers):
    """answers: list of (status_code, throttle_header, body) or an Exception, used in order."""
    requests = []
    queue = list(answers)

    def handler(request):
        requests.append(request)
        answer = queue.pop(0) if len(queue) > 1 else queue[0]
        if isinstance(answer, Exception):
            raise answer
        status_code, header, body = answer
        headers = {"X-Throttling-Control": header} if header else {}
        return httpx.Response(status_code, headers=headers, text=body)

    fake = FakeTime()
    client = pubchem.PubChemClient(
        cache_dir=tmp_path / "cache",
        http_client=httpx.Client(transport=httpx.MockTransport(handler)),
        sleep=fake.sleep,
        clock=fake.clock,
    )
    return client, requests, fake


# ----- throttle header ---------------------------------------------------

def test_header_all_green():
    status = pubchem.parse_throttle_header(GREEN)
    assert (status.request_count, status.request_time, status.service) == ("green", "green", "green")
    assert status.worst == "green"
    assert status.blocked is False


def test_header_worst_indicator_wins():
    assert pubchem.parse_throttle_header(YELLOW).worst == "yellow"
    assert pubchem.parse_throttle_header(RED).worst == "red"
    assert pubchem.parse_throttle_header(BLACK_SERVICE).worst == "black"


def test_header_block_list_message_is_detected():
    status = pubchem.parse_throttle_header(BLOCKED)
    assert status.blocked is True
    assert status.message.startswith("On the blacklist")


def test_missing_header_gives_no_status():
    status = pubchem.parse_throttle_header(None)
    assert status.worst is None
    assert status.blocked is False


# ----- cache -------------------------------------------------------------

def test_repeated_request_never_hits_the_network(tmp_path):
    client, requests, _ = make_client(tmp_path, [(200, GREEN, '{"ok": true}')])
    first = client.get("compound/cid/1/cids/JSON")
    second = client.get("compound/cid/1/cids/JSON")
    assert len(requests) == 1
    assert first.from_cache is False
    assert second.from_cache is True
    assert second.text == first.text
    assert second.retrieved_at == first.retrieved_at
    assert second.url == pubchem.BASE_URL + "compound/cid/1/cids/JSON"


def test_cache_survives_a_new_client(tmp_path):
    client, requests, _ = make_client(tmp_path, [(200, GREEN, '{"ok": true}')])
    client.get("compound/cid/1/cids/JSON")
    other, other_requests, _ = make_client(tmp_path, [(500, None, "must not be called")])
    assert other.get("compound/cid/1/cids/JSON").json() == {"ok": True}
    assert other_requests == []


def test_cache_key_is_the_full_url(tmp_path):
    client, requests, _ = make_client(tmp_path, [(200, GREEN, "{}")])
    client.get("compound/cid/1/cids/JSON")
    client.get("compound/cid/2/cids/JSON")
    assert len(requests) == 2


# ----- rate ceiling and throttling ---------------------------------------

def test_never_faster_than_five_requests_per_second(tmp_path):
    client, requests, fake = make_client(tmp_path, [(200, GREEN, "{}")])
    start = fake.now
    for cid in range(1, 11):
        client.get(f"compound/cid/{cid}/cids/JSON")
    assert len(requests) == 10
    assert fake.now - start >= 9 * (1 / 5) - 1e-9
    assert all(seconds >= 0.2 - 1e-9 for seconds in fake.sleeps)


def test_yellow_halves_the_request_rate(tmp_path):
    client, _, fake = make_client(tmp_path, [(200, YELLOW, "{}")])
    client.get("compound/cid/1/cids/JSON")
    client.get("compound/cid/2/cids/JSON")   # waits 0.4 s: rate halved once
    client.get("compound/cid/3/cids/JSON")   # waits 0.8 s: halved again
    assert fake.sleeps == pytest.approx([0.4, 0.8])


def test_rate_is_restored_only_after_a_run_of_green(tmp_path):
    answers = [(200, YELLOW, "{}")] + [(200, GREEN, "{}")]
    client, _, fake = make_client(tmp_path, answers)
    for cid in range(1, 30):
        client.get(f"compound/cid/{cid}/cids/JSON")
    greens_needed = pubchem.GREENS_BEFORE_RESTORING_RATE
    assert fake.sleeps[: greens_needed - 1] == pytest.approx([0.4] * (greens_needed - 1))
    assert fake.sleeps[-1] == pytest.approx(0.2)


def test_red_stops_and_backs_off_exponentially(tmp_path):
    answers = [(200, RED, "{}"), (200, RED, "{}"), (200, BLACK_SERVICE, "{}"), (200, GREEN, "{}")]
    client, _, fake = make_client(tmp_path, answers)
    for cid in range(1, 5):
        client.get(f"compound/cid/{cid}/cids/JSON")
    assert fake.sleeps == pytest.approx([10.0, 20.0, 40.0])


def test_endless_red_makes_the_client_stop(tmp_path):
    client, requests, _ = make_client(tmp_path, [(200, RED, "{}")])
    with pytest.raises(pubchem.PubChemThrottledError):
        for cid in range(1, 50):
            client.get(f"compound/cid/{cid}/cids/JSON")
    assert len(requests) == pubchem.MAX_THROTTLE_STOPS_IN_A_ROW + 1


def test_block_list_stops_at_once_without_retry(tmp_path):
    client, requests, fake = make_client(tmp_path, [(503, BLOCKED, '{"Fault": {}}')])
    with pytest.raises(pubchem.PubChemBlockedError):
        client.get("compound/cid/1/cids/JSON")
    assert len(requests) == 1
    assert fake.sleeps == []


def test_after_a_block_nothing_more_is_sent(tmp_path):
    client, requests, _ = make_client(tmp_path, [(503, BLOCKED, '{"Fault": {}}')])
    for cid in (1, 2, 3):
        with pytest.raises(pubchem.PubChemBlockedError):
            client.get(f"compound/cid/{cid}/cids/JSON")
    assert len(requests) == 1


# ----- retries -----------------------------------------------------------

def test_5xx_is_retried_with_exponential_backoff(tmp_path):
    answers = [(503, GREEN, "busy"), (500, GREEN, "error"), (200, GREEN, '{"ok": true}')]
    client, requests, fake = make_client(tmp_path, answers)
    assert client.get("compound/cid/1/cids/JSON").json() == {"ok": True}
    assert len(requests) == 3
    assert fake.sleeps == pytest.approx([2.0, 4.0])


def test_timeout_is_retried(tmp_path):
    answers = [httpx.ReadTimeout("timed out"), (200, GREEN, '{"ok": true}')]
    client, requests, fake = make_client(tmp_path, answers)
    assert client.get("compound/cid/1/cids/JSON").json() == {"ok": True}
    assert len(requests) == 2
    assert fake.sleeps == pytest.approx([2.0])


def test_retries_are_capped(tmp_path):
    client, requests, fake = make_client(tmp_path, [(503, GREEN, "busy")])
    with pytest.raises(pubchem.PubChemUnavailableError):
        client.get("compound/cid/1/cids/JSON")
    assert len(requests) == pubchem.MAX_ATTEMPTS
    assert max(fake.sleeps) <= pubchem.RETRY_BACKOFF_CAP_SECONDS


def test_5xx_is_not_cached(tmp_path):
    client, requests, _ = make_client(tmp_path, [(503, GREEN, "busy")])
    with pytest.raises(pubchem.PubChemUnavailableError):
        client.get("compound/cid/1/cids/JSON")
    assert list((tmp_path / "cache").rglob("*.json")) == []


@pytest.mark.parametrize("status_code", [400, 404])
def test_4xx_is_never_retried(tmp_path, status_code):
    client, requests, fake = make_client(tmp_path, [(status_code, GREEN, '{"Fault": {}}')])
    with pytest.raises(pubchem.PubChemRequestError) as caught:
        client.get("compound/cid/0/cids/JSON")
    assert caught.value.status_code == status_code
    assert len(requests) == 1
    # Asking again is answered from the cache, still without a second request.
    with pytest.raises(pubchem.PubChemRequestError):
        client.get("compound/cid/0/cids/JSON")
    assert len(requests) == 1


# ----- batching and identification ---------------------------------------

def test_cids_are_batched_as_comma_separated_lists(tmp_path):
    client, requests, _ = make_client(tmp_path, [(200, GREEN, "{}")])
    cids = list(range(1, 251))
    responses = client.compound_properties(cids, ["InChIKey", "MolecularFormula"])
    assert len(responses) == 3 and len(requests) == 3
    first_path = requests[0].url.path
    assert first_path == "/rest/pug/compound/cid/" + ",".join(str(c) for c in range(1, 101)) + \
        "/property/InChIKey,MolecularFormula/JSON"
    assert [len(group) for group in pubchem.batch_cids(cids)] == [100, 100, 50]


def test_user_agent_names_the_project_and_has_no_email(tmp_path):
    client, requests, _ = make_client(tmp_path, [(200, GREEN, "{}")])
    client.get("compound/cid/1/cids/JSON")
    user_agent = requests[0].headers["user-agent"]
    assert user_agent == config.USER_AGENT
    assert "asthma" in user_agent.lower()
    assert "@" not in user_agent


def test_base_url_and_ceiling_match_the_documented_policy():
    assert pubchem.BASE_URL == "https://pubchem.ncbi.nlm.nih.gov/rest/pug/"
    assert pubchem.MAX_REQUESTS_PER_SECOND == 5
