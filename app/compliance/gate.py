"""can_call(): the one check that every dial path must pass. There is no override.

These are the owner's own safety rules, based on TRAI's. They are not legal advice, and the rules
change: confirm the current ones with the phone operator.
"""

import re
from dataclasses import dataclass
from datetime import datetime, time, timedelta

from .. import db
from ..settings import IST, Agency, env, load_agency

INQUIRY_DAYS = 7
OPT_OUT_DAYS = 90
MAX_ATTEMPTS = 2
ATTEMPT_DAYS = 7
MAX_TEST_NUMBERS = 3
EARLIEST, LATEST = time(10), time(21)


def indian_mobile(text: str | None) -> str | None:
    """A mobile number as +91XXXXXXXXXX, or None if it is not an Indian mobile number."""
    digits = re.sub(r"[\s().-]", "", str(text or ""))
    match = re.fullmatch(r"(?:\+?91|0)?([6-9][0-9]{9})", digits)
    return f"+91{match[1]}" if match else None


def test_numbers() -> frozenset[str]:
    """Your own phones, from .env. More than 3, or a wrong number, means none are accepted."""
    raw = [n for n in env("TEST_NUMBERS").split(",") if n.strip()]
    clean = [indian_mobile(n) for n in raw]
    return frozenset() if len(raw) > MAX_TEST_NUMBERS or None in clean else frozenset(clean)


def _clock(value, default: time) -> time:
    try:
        # YAML can read an unquoted 10:30 as the number 630.
        return time(*divmod(value, 60)) if isinstance(value, int) else time.fromisoformat(str(value))
    except ValueError:
        return default


def calling_hours(agency: Agency) -> tuple[time, time]:
    """The hours from config, never wider than 10:00 to 21:00."""
    start = max(_clock(agency.call_from, time(10)), EARLIEST)
    end = min(_clock(agency.call_until, time(19)), LATEST)
    return start, end


@dataclass(frozen=True)
class Decision:
    ok: bool
    reasons: list[str]


def _when(text: str | None) -> datetime | None:
    try:
        at = datetime.fromisoformat(text or "")
    except ValueError:
        return None
    return at if at.tzinfo else at.replace(tzinfo=IST)


def _consent_problems(lead: dict, now: datetime) -> list[str]:
    kind = lead.get("consent_type")
    if kind not in ("inquiry", "explicit"):
        return ["Is lead ki sehmati (consent) ka record nahi hai."]
    found = []
    for key, label in (
        ("consent_source", "Sehmati kahan se mili, yeh nahi likha hai."),
        ("consent_proof", "Sehmati ka saboot nahi likha hai."),
    ):
        if not str(lead.get(key) or "").strip():
            found.append(label)
    at = _when(lead.get("consent_at"))
    if at is None or at > now:
        found.append("Sehmati ki sahi date nahi hai.")
    elif kind == "inquiry" and now - at > timedelta(days=INQUIRY_DAYS):
        found.append(f"Inquiry {INQUIRY_DAYS} din se purani hai. Dobara sehmati chahiye.")
    if lead.get("consent_withdrawn_at"):
        found.append("Client ne apni sehmati wapas le li hai.")
    return found


def _real_lead_problems(lead: dict, now: datetime) -> list[str]:
    found = []
    checked = _when(lead.get("dnd_checked_at"))
    if checked is None or checked > now:
        found.append("DND check ki date record nahi hai.")
    if lead.get("consent_type") == "explicit" and not lead.get("consent_register_ref"):
        found.append("Sehmati operator ke Consent Register mein darj nahi hai.")
    if lead.get("consent_type") == "inquiry" and env("INQUIRY_CALLS_CONFIRMED").lower() != "true":
        found.append("Operator ne likh kar confirm nahi kiya ki inquiry wale leads ko call kar sakte hain.")
    if env("GO_LIVE").lower() != "true":
        found.append("Asli leads ko call karna abhi band hai (GO_LIVE). Yeh Phase 4 mein khulega.")
    if not re.fullmatch(r"(?:\+?91|0)?140[0-9]{7}", re.sub(r"[\s-]", "", env("CALLER_NUMBER"))):
        found.append("Call karne wala number registered 140-series ka nahi hai.")
    return found


def can_call(lead: dict, now: datetime | None = None, agency: Agency | None = None) -> Decision:
    """Whether this lead may be called right now, with every reason if not."""
    now = now or datetime.now(IST)
    phone = indian_mobile(lead.get("phone"))
    if not phone:
        return Decision(False, ["Phone number sahi Indian mobile number nahi hai."])

    reasons = []
    if phone not in test_numbers():
        reasons += _consent_problems(lead, now) + _real_lead_problems(lead, now)

    if blocked := db.blocked_since(phone):
        fresh = (_when(blocked) + timedelta(days=OPT_OUT_DAYS)).astimezone(IST)
        reasons.append(
            "Yeh number do-not-call list mein hai."
            f" {fresh:%d %b %Y} se pehle nayi sehmati maangna bhi mana hai."
        )

    start, end = calling_hours(agency or load_agency())
    if not start <= now.astimezone(IST).time() < end:
        reasons.append(f"Call sirf {start:%H:%M} se {end:%H:%M} ke beech ho sakti hai (Indian time).")

    if db.attempts_since(phone, now - timedelta(days=ATTEMPT_DAYS)) >= MAX_ATTEMPTS:
        reasons.append(f"{ATTEMPT_DAYS} din mein {MAX_ATTEMPTS} baar call ho chuki hai.")
    return Decision(not reasons, reasons)
