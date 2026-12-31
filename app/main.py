"""Web server: login, practice calls and saved results."""

import asyncio
import contextlib
import hashlib
import secrets
import time
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from typing import Literal

from fastapi import Depends, FastAPI, HTTPException, Response, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from loguru import logger
from pydantic import BaseModel, Field

from . import auth, db, prompts
from .compliance import gate
from .live import hub
from .settings import DATA, IST, load_agency, load_secrets, save_agency
from .voice.services import VoiceError, voice_sample
from .voice.session import PracticeSession

WEB = Path(__file__).parent / "web"
TOKEN_SECS = 60

listen_tokens: dict[str, tuple[str, float]] = {}  # one-time token -> (call id, when made)
waiting: dict[str, PracticeSession] = {}  # one-time token -> call that has not connected yet
background: set[asyncio.Task] = set()


def _in_background(coro):
    task = asyncio.create_task(coro)
    background.add(task)
    task.add_done_callback(background.discard)


async def _clean_recordings():
    while True:
        try:
            if gone := db.delete_old_recordings(load_agency().recording_days):
                logger.info("Deleted {} old recordings", gone)
        except Exception as e:
            logger.error("Recording clean-up failed: {}", e)
        await asyncio.sleep(6 * 3600)


@asynccontextmanager
async def lifespan(_app):
    db.init()
    _in_background(_clean_recordings())
    yield
    for task in list(background):
        task.cancel()


app = FastAPI(title="AI Calling Agent", lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
logged_in = [Depends(auth.require_login)]


class Login(BaseModel):
    password: str = Field(max_length=200)


class Lead(BaseModel):
    name: str = Field("", max_length=60)
    business: str = Field("", max_length=200)
    service: str = Field("", max_length=40)
    notes: str = Field("", max_length=500)


class PracticeRequest(BaseModel):
    role: Literal["agent", "client"]
    voice: str = Field(max_length=60)
    mood: str = Field("busy", max_length=40)
    lead: Lead = Lead()
    lead_id: int | None = None


class VoiceRequest(BaseModel):
    voice: str = Field(max_length=60)


def _check_voice(agency, voice: str):
    if voice not in {v["id"] for v in agency.voices}:
        raise HTTPException(400, "Ye voice config/agency.yaml mein nahi hai.")


@app.post("/api/login")
async def login(body: Login, response: Response):
    expected = load_secrets().dashboard_password
    if not expected:
        raise HTTPException(503, ".env file mein DASHBOARD_PASSWORD daalo, phir app restart karo.")
    if not auth.check_password(body.password, expected):
        raise HTTPException(401, "Password galat hai.")
    # "secure" is left off because Phase 1 runs on http://localhost only.
    response.set_cookie(
        auth.COOKIE, auth.new_cookie(), max_age=auth.MAX_AGE, httponly=True, samesite="strict"
    )
    return {"ok": True}


@app.get("/api/setup", dependencies=logged_in)
async def setup():
    agency = load_agency()
    return {
        "problems": load_secrets().problems(),
        "missing": agency.missing(),
        "agent_name": agency.agent_name,
        "voices": agency.voices,
        "services": [{"id": s["id"], "name": s["name"]} for s in agency.services],
        "moods": list(prompts.moods()),
        "max_minutes": agency.max_minutes,
    }


@app.post("/api/voice-sample", dependencies=logged_in)
async def sample(body: VoiceRequest):
    agency, keys = load_agency(), load_secrets()
    _check_voice(agency, body.voice)
    text = prompts.opening(agency, {})
    # Saved on disk, so hearing the same sample twice costs nothing.
    name = hashlib.sha256(f"{body.voice}|{text}".encode()).hexdigest()[:20]
    path = DATA / "samples" / f"{name}.wav"
    if not path.exists():
        if not keys.sarvam_api_key:
            raise HTTPException(503, keys.problems()[0])
        try:
            audio = await voice_sample(keys, body.voice, text)
        except VoiceError as e:
            raise HTTPException(502, str(e)) from e
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(audio)
    return FileResponse(path, media_type="audio/wav")


@app.post("/api/practice", dependencies=logged_in)
async def practice(body: PracticeRequest):
    agency, keys = load_agency(), load_secrets()
    if problems := keys.problems():
        raise HTTPException(503, " ".join(problems))
    _check_voice(agency, body.voice)
    if body.mood not in prompts.moods():
        raise HTTPException(400, "Ye mood prompts/moods.yaml mein nahi hai.")
    # The lead's words are pretend here, so the agent gives a practice answer about their source.
    lead = {**body.lead.model_dump(), "consent_type": "inquiry", "consent_source": "our website form"}
    if body.lead_id is not None:
        saved = _lead(body.lead_id)
        # Never the phone number, so "call mat karna" in practice can't block a real lead.
        lead = {
            "name": saved["name"], "business": saved["business"], "notes": saved["notes"],
            "service": saved["service_interest"], "consent_source": saved["consent_source"],
            "consent_type": saved["consent_type"] or "inquiry",
        }  # fmt: skip
    session = PracticeSession(
        keys, agency, role=body.role, voice=body.voice, mood=body.mood, lead=lead,
        lead_id=body.lead_id,
    )  # fmt: skip
    for token, old in list(waiting.items()):
        if time.monotonic() - old.created > TOKEN_SECS:
            del waiting[token]
    waiting[session.token] = session
    return {"call_id": session.id, "token": session.token}


@app.websocket("/ws/practice")
async def practice_socket(websocket: WebSocket, token: str = ""):
    session = waiting.pop(token, None)  # works once
    if not session or time.monotonic() - session.created > TOKEN_SECS:
        await websocket.close(code=1008)
        return
    await websocket.accept()
    try:
        await session.run(websocket)
    finally:
        _in_background(session.after_call())


@app.get("/api/live", dependencies=logged_in)
async def live():
    return [call.info() for call in hub.calls.values()]


def _live(call_id: str) -> hub.LiveCall:
    if call_id not in hub.calls:
        raise HTTPException(404, "Yeh call ab nahi chal rahi hai.")
    return hub.calls[call_id]


@app.post("/api/live/{call_id}/listen", dependencies=logged_in)
async def listen_token(call_id: str):
    _live(call_id)
    now = time.monotonic()
    for token, (_, made) in list(listen_tokens.items()):
        if now - made > TOKEN_SECS:
            del listen_tokens[token]
    token = secrets.token_urlsafe(24)
    listen_tokens[token] = (call_id, now)
    return {"token": token}


@app.post("/api/live/{call_id}/end", dependencies=logged_in)
async def end_call(call_id: str):
    await _live(call_id).hang_up()
    return {"ok": True}


@app.websocket("/ws/listen/{call_id}")
async def listen(websocket: WebSocket, call_id: str, token: str = ""):
    allowed, made = listen_tokens.pop(token, (None, 0))  # works once, for one call
    call = hub.calls.get(call_id)
    if allowed != call_id or time.monotonic() - made > TOKEN_SECS or not call:
        await websocket.close(code=1008)
        return
    await websocket.accept()
    listener = call.join()

    async def send():
        while (item := await listener.next()) is not None:
            sending = websocket.send_text(item) if isinstance(item, str) else websocket.send_bytes(item)
            await asyncio.wait_for(sending, 15)  # a stuck browser is let go

    async def wait_for_close():
        # Whatever a listener sends is thrown away: listening can never put sound into the call.
        while (await websocket.receive())["type"] != "websocket.disconnect":
            pass

    tasks = [asyncio.create_task(send()), asyncio.create_task(wait_for_close())]
    try:
        await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
    finally:
        call.leave(listener)
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        with contextlib.suppress(RuntimeError, WebSocketDisconnect):
            await asyncio.wait_for(websocket.close(), 5)


class NewLead(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    business: str = Field("", max_length=200)
    phone: str = Field(max_length=20)
    service: str = Field("", max_length=40)
    notes: str = Field("", max_length=500)
    consent_type: Literal["", "inquiry", "explicit"] = ""
    consent_source: str = Field("", max_length=120)
    consent_at: str = Field("", max_length=30)
    consent_proof: str = Field("", max_length=300)
    consent_register_ref: str = Field("", max_length=100)


def _lead(lead_id: int) -> dict:
    found = db.lead(lead_id)
    if not found:
        raise HTTPException(404, "Yeh lead nahi mili.")
    return found


@app.get("/api/leads", dependencies=logged_in)
async def leads():
    agency = load_agency()
    found = db.rows("SELECT * FROM leads ORDER BY id DESC LIMIT 500")
    for lead in found:
        decision = gate.can_call(lead, agency=agency)
        lead["can_call"], lead["reasons"] = decision.ok, decision.reasons
        lead["is_test"] = lead["phone"] in gate.test_numbers()
    return found


@app.post("/api/leads", dependencies=logged_in)
async def add_lead(body: NewLead):
    phone = gate.indian_mobile(body.phone)
    if not phone:
        raise HTTPException(400, "Sahi Indian mobile number likho, jaise 98123 45678.")
    if not body.name.strip():
        raise HTTPException(400, "Lead ka naam likho.")
    if db.rows("SELECT 1 FROM leads WHERE phone=?", phone):
        raise HTTPException(409, "Is number ki lead pehle se hai.")
    if db.blocked_since(phone):
        raise HTTPException(409, "Yeh number do-not-call list mein hai, isliye lead nahi ban sakti.")
    if body.service and not load_agency().service(body.service):
        raise HTTPException(400, "Yeh service config/agency.yaml mein nahi hai.")
    consent = {}
    if body.consent_type:
        try:
            at = datetime.fromisoformat(body.consent_at)
        except ValueError as e:
            raise HTTPException(400, "Sehmati kab mili, woh date aur time bharo.") from e
        at = at.astimezone(IST) if at.tzinfo else at.replace(tzinfo=IST)
        if at > datetime.now(IST):
            raise HTTPException(400, "Sehmati ki date aage ki nahi ho sakti.")
        consent = {
            "consent_type": body.consent_type, "consent_source": body.consent_source.strip(),
            "consent_at": at.isoformat(timespec="minutes"), "consent_proof": body.consent_proof.strip(),
            "consent_register_ref": body.consent_register_ref.strip() or None,
        }  # fmt: skip
    lead_id = db.insert(
        "leads", name=body.name.strip(), business=body.business.strip(), phone=phone,
        service_interest=body.service, notes=body.notes.strip(), created_at=db.now(), **consent,
    )  # fmt: skip
    return {"id": lead_id}


@app.post("/api/leads/{lead_id}/{action}", dependencies=logged_in)
async def lead_action(lead_id: int, action: Literal["dnd-checked", "withdraw", "block"]):
    lead = _lead(lead_id)
    if action == "dnd-checked":
        db.update_lead(lead_id, dnd_checked_at=db.now())
    elif action == "withdraw":
        db.update_lead(lead_id, consent_withdrawn_at=db.now())
    else:
        db.block_number(lead["phone"], None, "added by owner")
        db.update_lead(lead_id, status="do_not_call")
    return {"ok": True}


class SettingsForm(BaseModel):
    agency_name: str = Field("", max_length=60)
    owner_name: str = Field("", max_length=60)
    agent_name: str = Field(min_length=1, max_length=40)
    portfolio_link: str = Field("", max_length=300)
    meeting_slots: str = Field("", max_length=200)
    prices: dict[str, int | None] = {}
    max_minutes: float = Field(ge=1, le=6)
    recording_days: int = Field(ge=1, le=365)
    call_from: str = Field(pattern=r"^[0-2]\d:[0-5]\d$")
    call_until: str = Field(pattern=r"^[0-2]\d:[0-5]\d$")


@app.get("/api/settings", dependencies=logged_in)
async def read_settings():
    agency, keys = load_agency(), load_secrets()
    start, end = gate.calling_hours(agency)
    return {
        "agency_name": agency.agency_name, "owner_name": agency.owner_name,
        "agent_name": agency.agent_name, "portfolio_link": agency.portfolio_link,
        "meeting_slots": agency.meeting_slots, "max_minutes": agency.max_minutes,
        "recording_days": agency.recording_days,
        "call_from": f"{start:%H:%M}", "call_until": f"{end:%H:%M}",
        "services": [{k: s[k] for k in ("id", "name", "price_from")} for s in agency.services],
        # Only whether each key is there. The keys themselves never leave the server.
        "keys": {"sarvam": bool(keys.sarvam_api_key), "anthropic": bool(keys.anthropic_api_key)},
        "llm_provider": keys.llm_provider,
    }  # fmt: skip


@app.post("/api/settings", dependencies=logged_in)
async def write_settings(body: SettingsForm):
    agency = load_agency()
    if any(p is not None and not 1 <= p <= 100_000_000 for p in body.prices.values()):
        raise HTTPException(400, "Price ek sahi number hona chahiye, jaise 15000. Pata nahi to khaali chhodo.")
    if set(body.prices) - {s["id"] for s in agency.services}:
        raise HTTPException(400, "Yeh service config/agency.yaml mein nahi hai.")
    link = body.portfolio_link.strip()
    if link and not link.startswith(("https://", "http://")):
        raise HTTPException(400, "Portfolio link https:// se shuru hona chahiye.")
    if not "10:00" <= body.call_from < body.call_until <= "21:00":
        raise HTTPException(400, "Call ka samay 10:00 se 21:00 ke beech hi ho sakta hai.")
    names = {
        k: prompts.clean(getattr(body, k)) or None
        for k in ("agency_name", "owner_name", "agent_name", "meeting_slots")
    }
    if not names["agent_name"]:
        raise HTTPException(400, "Agent ka naam likho.")
    save_agency(
        {**names, "portfolio_link": link or None},
        body.prices,
        {
            "max_minutes": body.max_minutes, "recording_days": body.recording_days,
            "from": body.call_from, "until": body.call_until,
        },
    )  # fmt: skip
    return {"ok": True}


@app.get("/api/calls", dependencies=logged_in)
async def calls():
    return {"numbers": db.numbers(), "calls": db.recent_calls()}


@app.get("/api/calls/{call_id}", dependencies=logged_in)
async def call(call_id: str):
    found = db.call_detail(call_id)
    if not found:
        raise HTTPException(404, "Ye call nahi mili.")
    return found


@app.get("/api/calls/{call_id}/recording", dependencies=logged_in)
async def recording(call_id: str):
    found = db.rows("SELECT recording_path FROM calls WHERE id=?", call_id)
    path = DATA / found[0]["recording_path"] if found and found[0]["recording_path"] else None
    if not path or not path.exists():
        raise HTTPException(404, "Is call ki recording nahi hai.")
    return FileResponse(path, media_type="audio/wav")


app.mount("/", StaticFiles(directory=WEB, html=True), name="web")
