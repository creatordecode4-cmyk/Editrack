"""Settings: secrets come from .env, business facts from config/agency.yaml."""

import os
from dataclasses import dataclass, field
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml
from dotenv import load_dotenv
from ruamel.yaml import YAML

ROOT = Path(__file__).resolve().parent.parent
DATA = Path(os.environ.get("CALLING_AGENT_DATA", ROOT / "data"))
IST = ZoneInfo("Asia/Kolkata")

load_dotenv(ROOT / ".env")
AGENCY_FILE = Path(os.environ.get("CALLING_AGENT_CONFIG", ROOT / "config" / "agency.yaml"))


def env(name: str, default: str = "") -> str:
    return os.environ.get(name, "").strip() or default


@dataclass(frozen=True)
class Secrets:
    """Everything read from the environment. The repr hides keys so logs can't leak them."""

    dashboard_password: str = field(repr=False)
    sarvam_api_key: str = field(repr=False)
    anthropic_api_key: str = field(repr=False)
    llm_provider: str
    sarvam_llm_model: str
    anthropic_model: str
    # Overridden only by the tests, which run a fake Sarvam server.
    sarvam_http: str
    sarvam_ws: str

    def problems(self) -> list[str]:
        """What is missing in .env, in words a beginner can act on."""
        found = []
        if not self.sarvam_api_key:
            found.append("SARVAM_API_KEY khaali hai. .env file mein Sarvam ki key daalo.")
        if self.llm_provider not in ("sarvam", "anthropic"):
            found.append('LLM_PROVIDER sirf "sarvam" ya "anthropic" ho sakta hai.')
        if self.llm_provider == "anthropic" and not self.anthropic_api_key:
            found.append("LLM_PROVIDER=anthropic hai, lekin ANTHROPIC_API_KEY khaali hai.")
        return found


def load_secrets() -> Secrets:
    return Secrets(
        dashboard_password=env("DASHBOARD_PASSWORD"),
        sarvam_api_key=env("SARVAM_API_KEY"),
        anthropic_api_key=env("ANTHROPIC_API_KEY"),
        llm_provider=env("LLM_PROVIDER", "sarvam").lower(),
        sarvam_llm_model=env("SARVAM_LLM_MODEL", "sarvam-105b"),
        anthropic_model=env("ANTHROPIC_MODEL", "claude-haiku-5-5"),
        sarvam_http=env("SARVAM_HTTP_URL", "https://api.sarvam.ai"),
        sarvam_ws=env("SARVAM_WS_URL", "wss://api.sarvam.ai"),
    )


def _filled(value) -> bool:
    """A value still written as [placeholder] counts as not filled in."""
    return value is not None and str(value).strip() != "" and not str(value).strip().startswith("[")


class Agency:
    """config/agency.yaml. Unset values stay None, so nothing can be invented from them."""

    def __init__(self, raw: dict):
        def get(key):
            return raw.get(key) if _filled(raw.get(key)) else None

        self.agency_name = get("agency_name")
        self.owner_name = get("owner_name")
        self.agent_name = get("agent_name") or "Riya"
        self.portfolio_link = get("portfolio_link")
        self.meeting_slots = get("meeting_slots")
        self.services = [
            {**s, "price_from": s.get("price_from") if _filled(s.get("price_from")) else None}
            for s in raw.get("services") or []
        ]
        call = raw.get("call") or {}
        self.max_minutes = float(call.get("max_minutes", 6))
        self.recording_days = int(call.get("recording_days", 30))
        self.call_from = call.get("from", "10:00")
        self.call_until = call.get("until", "19:00")
        self.voices = raw.get("voices") or []

    @property
    def spoken_agency(self) -> str:
        return self.agency_name or "हमारी creative agency"

    @property
    def spoken_owner(self) -> str:
        return self.owner_name or "हमारे team head"

    def missing(self) -> list[str]:
        names = []
        if not self.agency_name:
            names.append("agency_name")
        if not self.owner_name:
            names.append("owner_name")
        names += [f"{s['name']} ka price" for s in self.services if s["price_from"] is None]
        if not self.portfolio_link:
            names.append("portfolio_link")
        if not self.meeting_slots:
            names.append("meeting_slots")
        return names

    def service(self, service_id: str) -> dict | None:
        return next((s for s in self.services if s["id"] == service_id), None)


def load_agency() -> Agency:
    """Read on every call, so edits to the file apply without a restart."""
    return Agency(yaml.safe_load(AGENCY_FILE.read_text(encoding="utf-8")) or {})


def save_agency(values: dict, prices: dict, call: dict):
    """Change these values in the file and keep its comments and everything else."""
    editor = YAML()
    editor.width = 200
    editor.preserve_quotes = True
    editor.indent(mapping=2, sequence=4, offset=2)
    editor.representer.add_representer(
        type(None), lambda r, _: r.represent_scalar("tag:yaml.org,2002:null", "null")
    )
    raw = editor.load(AGENCY_FILE.read_text(encoding="utf-8"))
    raw.update(values)
    for service in raw["services"]:
        if service["id"] in prices:
            service["price_from"] = prices[service["id"]]
    raw["call"].update(call)
    # Written beside the file and swapped in, so a crash cannot leave half a file.
    draft = AGENCY_FILE.with_suffix(".tmp")
    with draft.open("w", encoding="utf-8") as out:
        editor.dump(raw, out)
    draft.replace(AGENCY_FILE)
