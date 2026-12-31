"""Fill the editable prompt files with facts from config and the lead."""

from datetime import datetime

import yaml

from .settings import IST, ROOT, Agency

PROMPTS = ROOT / "prompts"


def _read(name: str) -> str:
    return (PROMPTS / name).read_text(encoding="utf-8")


def _fill(template: str, values: dict) -> str:
    """Replace {name} once per placeholder. Plain replace: other braces are left alone."""
    # One pass, so a value containing "{facts}" is never expanded again.
    out, rest = [], template
    while rest:
        start = rest.find("{")
        end = rest.find("}", start)
        if start < 0 or end < 0:
            break
        key = rest[start + 1 : end]
        if key in values:
            out.append(rest[:start] + str(values[key]))
            rest = rest[end + 1 :]
        else:
            out.append(rest[: start + 1])
            rest = rest[start + 1 :]
    return "".join(out) + rest


def clean(text: str | None, limit: int = 300) -> str:
    """Lead text is data: one line, bounded, and unable to close its own block."""
    return " ".join(str(text or "").replace("<", " ").replace(">", " ").split())[:limit]


def lines(agency: Agency, lead: dict | None = None) -> dict:
    """The fixed spoken lines, filled in. Without a lead name, "नमस्ते जी" becomes "नमस्ते"."""
    lead = lead or {}
    service = agency.service(lead.get("service") or "")
    values = {
        "lead_name": clean(lead.get("name"), 60),
        "agent": agency.agent_name,
        "agency": agency.spoken_agency,
        "owner": agency.spoken_owner,
        "service": service["spoken_name"] if service else "हमारी services",
    }
    raw = yaml.safe_load(_read("spoken_lines.yaml"))
    return {
        k: " ".join(_fill(v, values).split()).replace("नमस्ते जी,", "नमस्ते,")
        for k, v in raw.items()
    }


def opening(agency: Agency, lead: dict) -> str:
    kind = "opening_explicit" if lead.get("consent_type") == "explicit" else "opening_inquiry"
    return lines(agency, lead)[kind]


def _facts(agency: Agency) -> str:
    rows = []
    for s in agency.services:
        price = (
            f"starting price {s['price_from']} rupees"
            if s["price_from"] is not None
            else "price NOT KNOWN, say you will confirm"
        )
        rows.append(f"- {s['name']}: {price}. Good for: {s.get('good_for', '')}")
    link = "available, sent after the call" if agency.portfolio_link else "NOT KNOWN"
    rows.append(f"- Portfolio link: {link}")
    rows.append(f"- Free meeting slots: {agency.meeting_slots or 'NOT KNOWN, ask what suits them'}")
    return "\n".join(rows)


def sales_prompt(agency: Agency, lead: dict, now: datetime | None = None) -> str:
    now = now or datetime.now(IST)
    details = "\n".join(
        f"{label}: {clean(lead.get(key)) or 'not known'}"
        for label, key in (("Name", "name"), ("Business", "business"), ("Notes", "notes"))
    )
    source = clean(lead.get("consent_source"), 120)
    return _fill(
        _read("sales_agent.md"),
        {
            "agent": agency.agent_name,
            "agency": agency.spoken_agency,
            "owner": agency.spoken_owner,
            "facts": _facts(agency),
            "lead": details,
            "consent_source": source or "you do not know, so say you will find out and confirm",
            "today": now.strftime("%A, %Y-%m-%d, %H:%M IST"),
        },
    )


def moods() -> dict:
    return yaml.safe_load(_read("moods.yaml"))


def client_prompt(agency: Agency, mood: str, lead: dict) -> str:
    return _fill(
        _read("client_roleplay.md"),
        {
            "agency": agency.spoken_agency,
            "business": clean(lead.get("business")) or "a shop that sells handmade kurtis online",
            "name": clean(lead.get("name"), 60) or "Neha",
            "mood": moods()[mood],
        },
    )


def review_prompt(role: str) -> str:
    return _read("after_call.md" if role == "agent" else "pitch_score.md")
