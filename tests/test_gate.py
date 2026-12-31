"""Every rule of can_call(), both passing and failing."""

from datetime import datetime, timedelta

import pytest

from app import db
from app.compliance import gate
from app.settings import IST, Agency

NOW = datetime(2027, 1, 4, 12, 0, tzinfo=IST)
_next = iter(range(9000000000, 9000009999))


@pytest.fixture
def live(monkeypatch):
    """Everything set up so that a good real lead passes."""
    monkeypatch.setenv("GO_LIVE", "true")
    monkeypatch.setenv("CALLER_NUMBER", "1401234567")
    monkeypatch.setenv("INQUIRY_CALLS_CONFIRMED", "true")


def lead(**changes) -> dict:
    return {
        "phone": f"+91{next(_next)}", "consent_type": "inquiry", "consent_source": "Instagram DM",
        "consent_at": (NOW - timedelta(days=2)).isoformat(), "consent_proof": "screenshot 12",
        "consent_register_ref": None, "consent_withdrawn_at": None,
        "dnd_checked_at": (NOW - timedelta(days=1)).isoformat(), **changes,
    }  # fmt: skip


def explicit(**changes):
    old = (NOW - timedelta(days=60)).isoformat()
    return lead(**{"consent_type": "explicit", "consent_register_ref": "CR-1", "consent_at": old, **changes})


def why(entry, now=NOW, agency=None) -> str:
    decision = gate.can_call(entry, now, agency or Agency({}))
    assert decision.ok == (not decision.reasons)
    return " ".join(decision.reasons)


def called(phone, mode="live", days_ago=1):
    lead_id = db.insert("leads", name="x", phone=phone, created_at=db.now())
    at = (NOW - timedelta(days=days_ago)).astimezone(db.UTC).isoformat(timespec="milliseconds")
    db.insert("calls", id=f"{phone}{mode}{days_ago}{lead_id}", lead_id=lead_id, mode=mode, started_at=at)


def test_good_leads_pass(live):
    assert why(lead()) == "" and why(explicit()) == ""


@pytest.mark.parametrize("change, reason", [
    ({"consent_type": None}, "record nahi hai"),
    ({"consent_type": "bought list"}, "record nahi hai"),
    ({"consent_source": " "}, "kahan se mili"),
    ({"consent_proof": None}, "saboot"),
    ({"consent_at": None}, "sahi date"),
    ({"consent_at": "kal"}, "sahi date"),
    ({"consent_at": (NOW + timedelta(days=1)).isoformat()}, "sahi date"),
    ({"consent_at": (NOW - timedelta(days=7, minutes=1)).isoformat()}, "7 din se purani"),
    ({"consent_withdrawn_at": NOW.isoformat()}, "wapas le li"),
    ({"dnd_checked_at": None}, "DND check"),
    ({"phone": "12345"}, "Phone number"),
    ({"phone": "+14155550123"}, "Phone number"),
])  # fmt: skip
def test_each_missing_piece_blocks_an_inquiry_lead(live, change, reason):
    assert reason in why(lead(**change))


def test_inquiry_is_good_for_exactly_seven_days(live):
    assert why(lead(consent_at=(NOW - timedelta(days=7)).isoformat())) == ""


def test_explicit_consent_needs_the_register_and_can_be_withdrawn(live):
    assert "Consent Register" in why(explicit(consent_register_ref=""))
    assert "wapas le li" in why(explicit(consent_withdrawn_at=NOW.isoformat()))


def test_inquiry_calls_wait_for_the_operators_letter(live, monkeypatch):
    monkeypatch.setenv("INQUIRY_CALLS_CONFIRMED", "")
    assert "Operator" in why(lead()) and why(explicit()) == ""


@pytest.mark.parametrize("name, value, reason", [
    ("GO_LIVE", "", "GO_LIVE"), ("GO_LIVE", "yes", "GO_LIVE"), ("CALLER_NUMBER", "", "140-series"),
    ("CALLER_NUMBER", "+912212345678", "140-series"), ("CALLER_NUMBER", "14012345678", "140-series"),
])  # fmt: skip
def test_go_live_and_140_number_are_required(live, monkeypatch, name, value, reason):
    monkeypatch.setenv(name, value)
    assert reason in why(lead())


@pytest.mark.parametrize("clock, ok", [
    ("09:59", False), ("10:00", True), ("18:59", True), ("19:00", False), ("23:00", False), ("03:00", False),
])  # fmt: skip
def test_calling_hours(live, clock, ok):
    at = datetime.fromisoformat(f"2027-01-04T{clock}:00+05:30")
    assert ("beech" not in why(lead(), at)) == ok
    # The same moment written in another time zone gives the same answer.
    assert ("beech" not in why(lead(), at.astimezone(db.UTC))) == ok


def test_hours_can_be_changed_but_never_past_the_limits(live):
    wide = Agency({"call": {"from": "06:00", "until": "23:30"}})
    assert [f"{t:%H:%M}" for t in gate.calling_hours(wide)] == ["10:00", "21:00"]
    unquoted = Agency({"call": {"from": 690, "until": 1080}})  # how YAML reads 11:30 and 18:00
    assert [f"{t:%H:%M}" for t in gate.calling_hours(unquoted)] == ["11:30", "18:00"]
    broken = Agency({"call": {"from": "subah", "until": 99999}})
    assert [f"{t:%H:%M}" for t in gate.calling_hours(broken)] == ["10:00", "19:00"]


def test_do_not_call_blocks_everyone_even_test_numbers(live, monkeypatch):
    entry = lead()
    db.block_number(entry["phone"], None)
    assert "do-not-call" in why(entry)
    monkeypatch.setenv("TEST_NUMBERS", entry["phone"])
    assert "do-not-call" in why(entry)


def test_two_attempts_in_seven_days(live):
    entry = lead()
    called(entry["phone"])
    called(entry["phone"], "practice")  # not a phone call
    called(entry["phone"], days_ago=8)  # too old to count
    assert why(entry) == ""
    called(entry["phone"], "test", 2)
    assert "2 baar" in why(entry)


def test_own_phone_needs_no_consent_but_keeps_the_hours(monkeypatch):
    mine = {"phone": "98123 45678"}
    assert why(mine) != ""
    monkeypatch.setenv("TEST_NUMBERS", "+919812345678, 9812345679")
    assert why(mine) == ""
    assert "beech" in why(mine, NOW.replace(hour=22))


@pytest.mark.parametrize("value", ["9812345678,9812345679,9812345670,9812345671", "9812345678,abc"])
def test_a_wrong_test_list_allows_nobody(monkeypatch, value):
    monkeypatch.setenv("TEST_NUMBERS", value)
    assert gate.test_numbers() == frozenset()


@pytest.mark.parametrize("text, clean", [
    ("98123 45678", "+919812345678"), ("+91-98123-45678", "+919812345678"), ("09812345678", "+919812345678"),
    ("919812345678", "+919812345678"), ("5812345678", None), ("981234567", None), ("", None), (None, None),
    ("९८१२३४५६७८", None),
])  # fmt: skip
def test_phone_numbers(text, clean):
    assert gate.indian_mobile(text) == clean
